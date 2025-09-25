import json
import os
from datetime import datetime
from typing import Any, Dict, Tuple

import boto3
import intrinio_sdk as intrinio
import pandas as pd
from botocore.exceptions import ClientError


class GetEFTandStockTickersLambda:
    def __init__(self):
        self.s3_bucket = os.environ.get("S3_BUCKET")
        self.aws_region = "us-west-2"  # Fixed region for this deployment

        if not self.s3_bucket:
            raise ValueError("Missing required environment variable: S3_BUCKET")

        # Initialize AWS clients
        self.s3_client = boto3.client("s3", region_name=self.aws_region)
        self.cloudwatch = boto3.client("cloudwatch", region_name=self.aws_region)

    def get_secrets_intrinio_api_key(self) -> str:
        """Get Intrinio API key from AWS Secrets Manager"""
        secret_name = "INTRINIO_API_KEY"
        region_name = "us-west-2"

        # Create a Secrets Manager client
        session = boto3.session.Session()
        client = session.client(service_name="secretsmanager", region_name=region_name)

        try:
            get_secret_value_response = client.get_secret_value(SecretId=secret_name)
        except ClientError as e:
            print(f"❌ Error retrieving secret {secret_name}: {e}")
            raise e

        # Decrypts secret using the associated KMS key.
        str_secret = get_secret_value_response["SecretString"]
        dict_secret = json.loads(str_secret)

        return dict_secret["INTRINIO_API_KEY"]

    def get_etf_and_stock_tickers(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Get ETF and stock tickers from Intrinio API"""
        intrinio_api_key = self.get_secrets_intrinio_api_key()

        intrinio.ApiClient().set_api_key(intrinio_api_key)
        intrinio.ApiClient().allow_retries(True)

        # Getting the ETF tickers in intrinio
        active = True
        delisted = False
        code = "ETF"
        currency = "USD"
        ticker = ""
        name = ""
        composite_mic = "USCOMP"
        exchange_mic = ""
        stock_prices_after = ""
        stock_prices_before = ""
        cik = ""
        figi = ""
        composite_figi = ""
        share_class_figi = ""
        figi_unique_id = ""
        include_non_figi = False
        page_size = 4000
        primary_listing = ""

        print("📊 Fetching ETF tickers...")
        i = 0
        df_etf_tickers = pd.DataFrame()
        dict_data = None  # Initialize dict_data

        while True:
            if i == 0:
                next_page = ""
            else:
                next_page = dict_data["next_page"]

            response = intrinio.SecurityApi().get_all_securities(
                active=active,
                delisted=delisted,
                code=code,
                currency=currency,
                ticker=ticker,
                name=name,
                composite_mic=composite_mic,
                exchange_mic=exchange_mic,
                stock_prices_after=stock_prices_after,
                stock_prices_before=stock_prices_before,
                cik=cik,
                figi=figi,
                composite_figi=composite_figi,
                share_class_figi=share_class_figi,
                figi_unique_id=figi_unique_id,
                include_non_figi=include_non_figi,
                page_size=page_size,
                primary_listing=primary_listing,
                next_page=next_page,
            )
            dict_data = response.to_dict()

            df_ticker_names = pd.DataFrame(
                [
                    (each_security["ticker"], each_security["name"])
                    for each_security in dict_data["securities"]
                ],
                columns=["Ticker", "Name"],
            )

            # Set ticker as index
            df_ticker_names = df_ticker_names.copy()
            df_ticker_names = df_ticker_names.set_index("Ticker")

            # Sort by index
            df_ticker_names = df_ticker_names.sort_index()

            # Dropping duplicate tickers
            df_ticker_names.index.drop_duplicates()

            if df_etf_tickers.empty:
                df_etf_tickers = df_ticker_names.copy()
            else:
                df_etf_tickers = pd.concat([df_etf_tickers, df_ticker_names])

            if dict_data["next_page"] is None:
                break

            i = i + 1

        # Sort by index
        df_etf_tickers = df_etf_tickers.sort_index()

        # Dropping duplicate tickers
        df_etf_tickers.index.drop_duplicates()

        print(f"✅ Found {len(df_etf_tickers)} ETF tickers")

        # Getting the stock tickers in intrinio
        code = "EQS"

        print("📊 Fetching stock tickers...")
        i = 0
        df_stock_tickers = pd.DataFrame()

        while True:
            if i == 0:
                next_page = ""
            else:
                next_page = dict_data["next_page"]

            response = intrinio.SecurityApi().get_all_securities(
                active=active,
                delisted=delisted,
                code=code,
                currency=currency,
                ticker=ticker,
                name=name,
                composite_mic=composite_mic,
                exchange_mic=exchange_mic,
                stock_prices_after=stock_prices_after,
                stock_prices_before=stock_prices_before,
                cik=cik,
                figi=figi,
                composite_figi=composite_figi,
                share_class_figi=share_class_figi,
                figi_unique_id=figi_unique_id,
                include_non_figi=include_non_figi,
                page_size=page_size,
                primary_listing=primary_listing,
                next_page=next_page,
            )
            dict_data = response.to_dict()

            df_ticker_names = pd.DataFrame(
                [
                    (each_security["ticker"], each_security["name"])
                    for each_security in dict_data["securities"]
                ],
                columns=["Ticker", "Name"],
            )

            # Set ticker as index
            df_ticker_names = df_ticker_names.copy()
            df_ticker_names = df_ticker_names.set_index("Ticker")

            # Sort by index
            df_ticker_names = df_ticker_names.sort_index()

            # Dropping duplicate tickers
            df_ticker_names.index.drop_duplicates()

            if df_stock_tickers.empty:
                df_stock_tickers = df_ticker_names.copy()
            else:
                df_stock_tickers = pd.concat([df_stock_tickers, df_ticker_names])

            if dict_data["next_page"] is None:
                break

            i = i + 1

        # Sort by index
        df_stock_tickers = df_stock_tickers.sort_index()

        # Dropping duplicate tickers
        df_stock_tickers.index.drop_duplicates()

        print(f"✅ Found {len(df_stock_tickers)} stock tickers")

        return df_etf_tickers, df_stock_tickers

    def upload_to_s3(self, df: pd.DataFrame, filename: str) -> str:
        """Upload DataFrame as CSV to S3"""
        try:
            # Convert DataFrame to CSV string
            csv_content = df.to_csv()

            # Upload to S3
            s3_key = f"security_classification/{filename}"

            self.s3_client.put_object(
                Bucket=self.s3_bucket,
                Key=s3_key,
                Body=csv_content.encode("utf-8"),
                ContentType="text/csv",
                ServerSideEncryption="AES256",
            )

            print(f"✅ Uploaded {filename} to s3://{self.s3_bucket}/{s3_key}")
            return s3_key

        except Exception as e:
            print(f"❌ Error uploading {filename} to S3: {e}")
            raise

    def send_cloudwatch_metric(
        self, metric_name: str, value: float, unit: str = "Count"
    ):
        """Send custom metric to CloudWatch"""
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
            print(f"⚠️ Warning: Could not send CloudWatch metric: {e}")

    def run(self) -> Dict[str, Any]:
        """Main execution method"""
        start_time = datetime.utcnow()
        uploaded_files = []

        try:
            print("🚀 Starting ETF and Stock tickers download process...")
            print(f"☁️ S3 bucket: {self.s3_bucket}")
            print(f"🌍 AWS region: {self.aws_region}")

            # Get ETF and stock tickers
            df_etf_tickers, df_stock_tickers = self.get_etf_and_stock_tickers()

            # Upload ETF tickers to S3
            etf_s3_key = self.upload_to_s3(df_etf_tickers, "dfEtfTickers.csv")
            uploaded_files.append(etf_s3_key)

            # Upload stock tickers to S3
            stock_s3_key = self.upload_to_s3(df_stock_tickers, "dfStockTickers.csv")
            uploaded_files.append(stock_s3_key)

            # Calculate execution time
            execution_time = (datetime.utcnow() - start_time).total_seconds()

            # Send metrics to CloudWatch
            self.send_cloudwatch_metric("ExecutionTime", execution_time, "Seconds")
            self.send_cloudwatch_metric("ETFCount", len(df_etf_tickers))
            self.send_cloudwatch_metric("StockCount", len(df_stock_tickers))
            self.send_cloudwatch_metric("FilesUploaded", len(uploaded_files))

            result = {
                "statusCode": 200,
                "body": {
                    "message": "ETF and Stock tickers download completed successfully",
                    "execution_time_seconds": execution_time,
                    "etf_count": len(df_etf_tickers),
                    "stock_count": len(df_stock_tickers),
                    "uploaded_files": uploaded_files,
                    "timestamp": start_time.isoformat(),
                },
            }

            print("🎉 Process completed successfully!")
            print(f"📊 ETF tickers: {len(df_etf_tickers)}")
            print(f"📊 Stock tickers: {len(df_stock_tickers)}")
            print(f"📁 Uploaded {len(uploaded_files)} files to S3")
            print(f"⏱️ Execution time: {execution_time:.2f} seconds")

            return result

        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            error_message = f"Error in ETF and Stock tickers download: {str(e)}"

            print(f"❌ {error_message}")

            # Send error metric to CloudWatch
            self.send_cloudwatch_metric("ExecutionErrors", 1)

            return {
                "statusCode": 500,
                "body": {
                    "error": error_message,
                    "execution_time_seconds": execution_time,
                    "timestamp": start_time.isoformat(),
                },
            }


def lambda_handler(event, context):
    """
    AWS Lambda handler function

    Args:
        event: Lambda event data
        context: Lambda context object

    Returns:
        dict: Response with status code and body
    """
    try:
        downloader = GetEFTandStockTickersLambda()
        return downloader.run()
    except Exception as e:
        print(f"❌ Lambda handler error: {e}")
        return {
            "statusCode": 500,
            "body": {
                "error": f"Lambda handler error: {str(e)}",
                "timestamp": datetime.utcnow().isoformat(),
            },
        }


# For local testing
if __name__ == "__main__":
    # Set environment variables for local testing
    os.environ["S3_BUCKET"] = "plasmaartifact"
    os.environ["AWS_REGION"] = "us-west-2"

    result = lambda_handler({}, {})
    print(f"\nResult: {json.dumps(result, indent=2)}")
