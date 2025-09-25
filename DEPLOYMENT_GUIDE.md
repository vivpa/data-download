# AWS Lambda Deployment Guide

This guide will help you deploy both Lambda functions to AWS account `636062922651` using AWS Secrets Manager for the Intrinio API key.

## 🔐 Prerequisites

### 1. AWS Credentials
Configure AWS CLI with credentials for account `636062922651`:

```bash
aws configure
```

Enter:
- AWS Access Key ID: [your access key]
- AWS Secret Access Key: [your secret key]  
- Default region: us-west-2
- Default output format: json

### 2. Verify AWS Account
```bash
aws sts get-caller-identity
```
Should return account ID: `636062922651`

### 3. AWS Secrets Manager
Ensure the secret `INTRINIO_API_KEY` exists in AWS Secrets Manager in the `us-west-2` region.

## 🚀 Deployment Steps

### Step 1: Deploy Main Data Downloader

```bash
./deploy.sh
```

This will create:
- **Stack Name**: `intrinio-data-downloader`
- **Lambda Function**: `IntrinioDataDownloader-prod`
- **Schedule**: Daily at 9 AM UTC
- **S3 Path**: `s3://plasmaartifact/security_classification/`

### Step 2: Deploy ETF/Stock Tickers Downloader

```bash
./deploy_etf_stock_tickers.sh
```

This will create:
- **Stack Name**: `etf-stock-tickers-downloader`
- **Lambda Function**: `ETFStockTickers-prod`
- **Schedule**: Daily at 10 AM UTC
- **S3 Path**: `s3://plasmaartifact/security_classification/`

## 📋 What Gets Deployed

### Infrastructure Created:
- **2 Lambda Functions** (one for each data source)
- **2 EventBridge Rules** (daily scheduling)
- **S3 Bucket**: `plasmaartifact` (if it doesn't exist)
- **IAM Roles** with permissions for:
  - S3 access
  - Secrets Manager access
  - CloudWatch metrics
- **CloudWatch Log Groups** for monitoring
- **CloudWatch Alarms** for error detection
- **SNS Topic** for notifications

### S3 Structure:
```
s3://plasmaartifact/
└── security_classification/
    ├── etf_tickers.csv                    # From ETF/Stock tickers function
    ├── stock_tickers.csv                  # From ETF/Stock tickers function
    ├── earnings_data.csv                  # From main data downloader
    ├── dividend_data.csv                  # From main data downloader
    └── [other CSV files from Intrinio]    # From main data downloader
```

## 🔍 Verification

### Check CloudFormation Stacks:
```bash
aws cloudformation describe-stacks --region us-west-2
```

### Test Lambda Functions:
```bash
# Test main data downloader
aws lambda invoke \
  --function-name IntrinioDataDownloader-prod \
  --region us-west-2 \
  response1.json

# Test ETF/Stock tickers downloader  
aws lambda invoke \
  --function-name ETFStockTickers-prod \
  --region us-west-2 \
  response2.json
```

### Check S3 Bucket:
```bash
aws s3 ls s3://plasmaartifact/security_classification/ --region us-west-2
```

## 📊 Monitoring

### CloudWatch Logs:
- Main Data Downloader: `/aws/lambda/IntrinioDataDownloader-prod`
- ETF/Stock Tickers: `/aws/lambda/ETFStockTickers-prod`

### CloudWatch Alarms:
- Error alarms for both functions
- Duration alarms for both functions

### Custom Metrics:
- Execution time
- Number of records processed
- Success/failure counts

## 🛠️ Troubleshooting

### Common Issues:

1. **Secrets Manager Access Denied**
   ```
   Error retrieving secret INTRINIO_API_KEY: AccessDenied
   ```
   **Solution**: Ensure the Lambda execution role has `secretsmanager:GetSecretValue` permission

2. **S3 Access Denied**
   ```
   Error uploading to S3: AccessDenied
   ```
   **Solution**: Ensure the Lambda execution role has S3 write permissions

3. **Function Timeout**
   ```
   Task timed out after 15.00 seconds
   ```
   **Solution**: Increase Lambda timeout or optimize API calls

### Check Logs:
```bash
aws logs describe-log-groups --log-group-name-prefix "/aws/lambda/" --region us-west-2
aws logs get-log-events --log-group-name "/aws/lambda/IntrinioDataDownloader-prod" --log-stream-name "latest" --region us-west-2
```

## 🔄 Updates

To update the Lambda functions:

1. Modify the Python code
2. Run the deployment script again
3. The script will update the existing stack

## 🗑️ Cleanup

To remove all resources:

```bash
# Delete CloudFormation stacks
aws cloudformation delete-stack --stack-name intrinio-data-downloader --region us-west-2
aws cloudformation delete-stack --stack-name etf-stock-tickers-downloader --region us-west-2

# Wait for deletion to complete
aws cloudformation wait stack-delete-complete --stack-name intrinio-data-downloader --region us-west-2
aws cloudformation wait stack-delete-complete --stack-name etf-stock-tickers-downloader --region us-west-2
```

## 📞 Support

For issues:
- **AWS/Lambda**: Check CloudWatch logs and AWS documentation
- **Intrinio API**: Contact Intrinio support
- **Script Issues**: Check Python dependencies and AWS CLI configuration

