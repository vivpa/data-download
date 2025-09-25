#!/usr/bin/env python3
"""
Test script for GetEFTandStockTickers Lambda function
This script tests the Lambda function locally before deployment
"""

import json
import os
import sys
from datetime import datetime

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import the Lambda handler
from getEFTandStockTickers_lambda_handler import lambda_handler


def test_lambda_function():
    """Test the Lambda function locally"""
    print("🧪 Testing GetEFTandStockTickers Lambda function locally...")
    print("=" * 60)

    # Set environment variables for testing
    os.environ["S3_BUCKET"] = "plasmaartifact"
    os.environ["AWS_REGION"] = "us-west-2"

    print(f"📅 Test started at: {datetime.now().isoformat()}")
    print(f"☁️ S3 Bucket: {os.environ['S3_BUCKET']}")
    print(f"🌍 AWS Region: {os.environ['AWS_REGION']}")
    print()

    try:
        # Create test event
        test_event = {
            "test": True,
            "source": "local-test",
            "timestamp": datetime.now().isoformat(),
        }

        # Create mock context
        class MockContext:
            def __init__(self):
                self.function_name = "GetEFTandStockTickers-test"
                self.function_version = "1"
                self.invoked_function_arn = "arn:aws:lambda:us-west-2:123456789012:function:GetEFTandStockTickers-test"
                self.memory_limit_in_mb = 1024
                self.remaining_time_in_millis = 600000
                self.log_group_name = "/aws/lambda/GetEFTandStockTickers-test"
                self.log_stream_name = "2023/01/01/[$LATEST]test"
                self.aws_request_id = "test-request-id"

        mock_context = MockContext()

        print("🚀 Invoking Lambda function...")
        start_time = datetime.now()

        # Invoke the Lambda function
        result = lambda_handler(test_event, mock_context)

        end_time = datetime.now()
        execution_time = (end_time - start_time).total_seconds()

        print("✅ Lambda function execution completed!")
        print(f"⏱️ Execution time: {execution_time:.2f} seconds")
        print()

        # Display results
        print("📊 Results:")
        print("-" * 40)
        print(json.dumps(result, indent=2))
        print()

        # Check if execution was successful
        if result.get("statusCode") == 200:
            print("🎉 Test PASSED! Lambda function executed successfully.")

            body = result.get("body", {})
            if isinstance(body, dict):
                print(f"📈 ETF Count: {body.get('etf_count', 'N/A')}")
                print(f"📈 Stock Count: {body.get('stock_count', 'N/A')}")
                print(f"📁 Files Uploaded: {len(body.get('uploaded_files', []))}")

                uploaded_files = body.get("uploaded_files", [])
                if uploaded_files:
                    print("📂 Uploaded files:")
                    for file in uploaded_files:
                        print(f"   - {file}")
            else:
                print(f"📄 Response body: {body}")

        else:
            print("❌ Test FAILED! Lambda function returned an error.")
            print(f"Status Code: {result.get('statusCode')}")
            print(f"Error: {result.get('body', {}).get('error', 'Unknown error')}")
            return False

    except Exception as e:
        print(f"❌ Test FAILED with exception: {e}")
        import traceback

        traceback.print_exc()
        return False

    print()
    print("=" * 60)
    print("✅ Local test completed successfully!")
    return True


def main():
    """Main function"""
    print("GetEFTandStockTickers Lambda Function - Local Test")
    print("=" * 60)

    # Check if required environment variables are set
    required_vars = ["S3_BUCKET"]
    missing_vars = [var for var in required_vars if not os.environ.get(var)]

    if missing_vars:
        print(f"❌ Missing required environment variables: {', '.join(missing_vars)}")
        print("Please set the following environment variables:")
        for var in missing_vars:
            print(f"   export {var}=your_value")
        return False

    # Run the test
    success = test_lambda_function()

    if success:
        print("\n🎯 Next steps:")
        print("1. Deploy the Lambda function: ./deploy_getEFTandStockTickers.sh")
        print("2. Test the deployed function in AWS")
        print("3. Check S3 bucket for uploaded CSV files")
        print("4. Monitor CloudWatch logs for execution details")
    else:
        print("\n🔧 Troubleshooting:")
        print("1. Check AWS credentials are configured")
        print("2. Verify S3 bucket exists and is accessible")
        print("3. Ensure Intrinio API key is stored in Secrets Manager")
        print("4. Check network connectivity")

    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
