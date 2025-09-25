#!/usr/bin/env python3
"""
AWS Lambda handler for Intrinio data downloader.

This Lambda function downloads Wall Street Horizons data from Intrinio API,
extracts ZIP files, and uploads to S3. It's designed to run daily via EventBridge.
"""

import json
import os
import tempfile
import zipfile
from datetime import datetime
from typing import Any, Dict

import boto3
import intrinio_sdk as intrinio
import requests
from botocore.exceptions import ClientError
from intrinio_sdk.rest import ApiException


class IntrinioLambdaDownloader:
    """Lambda-optimized version of the Intrinio data downloader."""

    def __init__(self):
        """Initialize the Lambda downloader."""
        # Get configuration from environment variables
        self.s3_bucket = os.environ.get("S3_BUCKET")
        self.aws_region = "us-west-2"  # Fixed region for this deployment

        if not self.s3_bucket:
            raise ValueError("Missing required environment variable: S3_BUCKET")

        # Initialize Secrets Manager client first
        self.secrets_client = boto3.client(
            "secretsmanager", region_name=self.aws_region
        )

        # Get API key from Secrets Manager
        self.api_key = self.get_secret("INTRINIO_API_KEY")

        # Initialize Intrinio API client
        intrinio.ApiClient().set_api_key(self.api_key)
        intrinio.ApiClient().allow_retries(True)

        # Initialize S3 client
        self.s3_client = boto3.client("s3", region_name=self.aws_region)

        # Initialize CloudWatch Logs for monitoring
        self.cloudwatch = boto3.client("cloudwatch", region_name=self.aws_region)

    def get_secret(self, secret_name: str) -> str:
        """Retrieve a secret from AWS Secrets Manager."""
        try:
            response = self.secrets_client.get_secret_value(SecretId=secret_name)
            secret_string = response["SecretString"]

            # Try to parse as JSON first, then extract the API key
            try:
                secret_json = json.loads(secret_string)
                return secret_json.get("INTRINIO_API_KEY", secret_string)
            except json.JSONDecodeError:
                # If not JSON, return the string directly
                return secret_string

        except ClientError as e:
            print(f"❌ Error retrieving secret {secret_name}: {e}")
            raise

    def log_metric(self, metric_name: str, value: float, unit: str = "Count"):
        """Log custom metrics to CloudWatch."""
        try:
            self.cloudwatch.put_metric_data(
                Namespace="IntrinioDataDownloader",
                MetricData=[
                    {
                        "MetricName": metric_name,
                        "Value": value,
                        "Unit": unit,
                        "Timestamp": datetime.utcnow(),
                    }
                ],
            )
        except Exception as e:
            print(f"Warning: Could not log metric {metric_name}: {e}")

    def get_bulk_download_links(self):
        """Get all available bulk download links from Intrinio."""
        try:
            response = intrinio.BulkDownloadsApi().get_bulk_download_links()
            return response
        except ApiException as e:
            print(f"❌ Error getting bulk download links: {e}")
            raise

    def find_target_datasets(self, response):
        """Find the target datasets from the API response."""
        target_names = [
            "Wall Street Horizons - Earnings Records",
            "Wall Street Horizons - Dividend Records",
        ]

        target_datasets = []

        for dataset in response.bulk_downloads:
            if dataset.name in target_names:
                target_datasets.append(dataset)
                print(f"✅ Found dataset: {dataset.name}")

        if len(target_datasets) != 2:
            print(f"❌ Expected 2 datasets, found {len(target_datasets)}")
            raise ValueError(f"Expected 2 datasets, found {len(target_datasets)}")

        return target_datasets

    def download_file(self, url: str, filename: str, download_dir: str) -> str:
        """Download a file from URL to local directory."""
        file_path = os.path.join(download_dir, filename)

        print(f"📥 Downloading {filename}...")

        try:
            response = requests.get(url, stream=True, timeout=300)  # 5 minute timeout
            response.raise_for_status()

            total_size = int(response.headers.get("content-length", 0))
            downloaded_size = 0

            with open(file_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded_size += len(chunk)

            print(f"✅ Downloaded: {filename} ({downloaded_size:,} bytes)")
            self.log_metric("DownloadedBytes", downloaded_size, "Bytes")
            return file_path

        except requests.exceptions.RequestException as e:
            print(f"❌ Error downloading {filename}: {e}")
            raise

    def unzip_file(self, zip_path: str, extract_dir: str) -> list:
        """Unzip a file and return list of extracted files."""
        extracted_files = []

        print(f"📦 Extracting {os.path.basename(zip_path)}...")

        try:
            with zipfile.ZipFile(zip_path, "r") as zip_ref:
                zip_ref.extractall(extract_dir)

                for file_info in zip_ref.infolist():
                    extracted_path = os.path.join(extract_dir, file_info.filename)
                    if not file_info.is_dir():
                        extracted_files.append(extracted_path)
                        print(f"  ✅ Extracted: {file_info.filename}")

            self.log_metric("ExtractedFiles", len(extracted_files))
            return extracted_files

        except zipfile.BadZipFile as e:
            print(f"❌ Error extracting {zip_path}: {e}")
            raise

    def upload_to_s3(self, local_file_path: str, s3_key: str) -> bool:
        """Upload a file to S3."""
        try:
            print(f"☁️  Uploading {os.path.basename(local_file_path)} to S3...")

            file_size = os.path.getsize(local_file_path)

            self.s3_client.upload_file(
                local_file_path,
                self.s3_bucket,
                s3_key,
                ExtraArgs={
                    "ServerSideEncryption": "AES256",
                    "Metadata": {
                        "source": "intrinio-api",
                        "processed_date": datetime.utcnow().isoformat(),
                        "original_size": str(file_size),
                    },
                },
            )

            print(f"✅ Uploaded: s3://{self.s3_bucket}/{s3_key}")
            self.log_metric("UploadedBytes", file_size, "Bytes")
            return True

        except ClientError as e:
            print(f"❌ Error uploading to S3: {e}")
            return False

    def process_dataset(self, dataset, download_dir: str, extract_dir: str) -> list:
        """Process a single dataset: download, extract, and upload to S3."""
        dataset_name = dataset.name
        dataset_id = dataset.id
        links = dataset.links

        print(f"\n🔄 Processing: {dataset_name}")
        print(f"   Dataset ID: {dataset_id}")
        print(f"   Files: {len(links)}")

        uploaded_files = []

        for link in links:
            filename = link.name
            url = link.url

            # Download file
            zip_path = self.download_file(url, filename, download_dir)

            # Extract zip file
            extracted_files = self.unzip_file(zip_path, extract_dir)

            # Upload extracted files to S3
            for extracted_file in extracted_files:
                # Create S3 key directly in security_classification folder (no subdirectories)
                s3_key = f"security_classification/{os.path.basename(extracted_file)}"

                if self.upload_to_s3(extracted_file, s3_key):
                    uploaded_files.append(s3_key)

        return uploaded_files

    def run(self) -> Dict[str, Any]:
        """Main execution method for Lambda."""
        start_time = datetime.utcnow()

        print("🚀 Starting Intrinio data download and S3 upload process...")
        print(f"📊 Target datasets:")
        print("   - Wall Street Horizons - Earnings Records")
        print("   - Wall Street Horizons - Dividend Records")
        print(f"☁️  S3 bucket: {self.s3_bucket}")
        print(f"🌍 AWS region: {self.aws_region}")

        try:
            # Create temporary directories
            with tempfile.TemporaryDirectory() as temp_dir:
                download_dir = os.path.join(temp_dir, "downloads")
                extract_dir = os.path.join(temp_dir, "extracted")

                os.makedirs(download_dir, exist_ok=True)
                os.makedirs(extract_dir, exist_ok=True)

                print(f"\n📁 Using temporary directory: {temp_dir}")

                # Get bulk download links
                print("\n🔍 Fetching available datasets...")
                response = self.get_bulk_download_links()

                # Find target datasets
                target_datasets = self.find_target_datasets(response)

                # Process each dataset
                all_uploaded_files = []

                for dataset in target_datasets:
                    uploaded_files = self.process_dataset(
                        dataset, download_dir, extract_dir
                    )
                    all_uploaded_files.extend(uploaded_files)

                # Calculate execution time
                execution_time = (datetime.utcnow() - start_time).total_seconds()

                # Log metrics
                self.log_metric("ExecutionTime", execution_time, "Seconds")
                self.log_metric("ProcessedDatasets", len(target_datasets))
                self.log_metric("UploadedFiles", len(all_uploaded_files))
                self.log_metric("SuccessfulExecutions", 1)

                # Summary
                result = {
                    "statusCode": 200,
                    "body": {
                        "message": "Process completed successfully",
                        "processed_datasets": len(target_datasets),
                        "uploaded_files": len(all_uploaded_files),
                        "execution_time_seconds": execution_time,
                        "s3_bucket": self.s3_bucket,
                        "uploaded_files": all_uploaded_files,
                    },
                }

                print(f"\n🎉 Process completed successfully!")
                print(f"📊 Processed {len(target_datasets)} datasets")
                print(f"📁 Uploaded {len(all_uploaded_files)} files to S3")
                print(f"⏱️  Execution time: {execution_time:.2f} seconds")

                return result

        except Exception as e:
            # Log error metrics
            self.log_metric("FailedExecutions", 1)

            error_result = {
                "statusCode": 500,
                "body": {
                    "message": f"Process failed: {str(e)}",
                    "error": str(e),
                    "execution_time_seconds": (
                        datetime.utcnow() - start_time
                    ).total_seconds(),
                },
            }

            print(f"\n❌ Process failed: {e}")
            raise Exception(json.dumps(error_result))


def lambda_handler(event, context):
    """
    AWS Lambda handler function.

    Args:
        event: Lambda event object
        context: Lambda context object

    Returns:
        Dict containing status code and response body
    """
    try:
        # Initialize downloader
        downloader = IntrinioLambdaDownloader()

        # Run the process
        result = downloader.run()

        return result

    except Exception as e:
        print(f"❌ Lambda execution failed: {e}")

        return {
            "statusCode": 500,
            "body": {"message": "Lambda execution failed", "error": str(e)},
        }


# For local testing
if __name__ == "__main__":
    # Set environment variables for local testing
    os.environ["S3_BUCKET"] = "plasmaartifact"  # Replace with your bucket
    os.environ["AWS_REGION"] = "us-west-2"

    # Test the handler
    result = lambda_handler({}, {})
    print(f"\nResult: {json.dumps(result, indent=2)}")
