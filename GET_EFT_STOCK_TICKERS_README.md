# GetEFTandStockTickers Lambda Function

This Lambda function is based on the original `getEFTandStockTickers.py` script and provides an alternative implementation for downloading ETF and stock tickers from the Intrinio API.

## 🎯 Overview

The `GetEFTandStockTickers` Lambda function downloads ETF and stock ticker data from the Intrinio API, processes it using pandas DataFrames, and uploads the results as CSV files to S3.

## 📊 Features

- **ETF Tickers**: Downloads all ETF tickers (code='ETF') from Intrinio API
- **Stock Tickers**: Downloads all stock tickers (code='EQS') from Intrinio API
- **Pandas Processing**: Uses pandas DataFrames for data manipulation and processing
- **CSV Output**: Generates `dfEtfTickers.csv` and `dfStockTickers.csv` files
- **S3 Upload**: Automatically uploads CSV files to S3 bucket
- **ARM64 Architecture**: Uses ARM64 Lambda for better price-performance
- **Daily Scheduling**: Runs automatically at 11 AM UTC daily
- **CloudWatch Monitoring**: Includes error and duration alarms

## 🏗️ Architecture

### Lambda Function Configuration
- **Runtime**: Python 3.9
- **Architecture**: ARM64 (Graviton2)
- **Memory**: 1024 MB
- **Timeout**: 10 minutes
- **Handler**: `getEFTandStockTickers_lambda_handler.lambda_handler`

### Schedule
- **Frequency**: Daily at 11 AM UTC
- **EventBridge Rule**: `GetEFTandStockTickers-Schedule-{Environment}`
- **Cron Expression**: `cron(0 11 * * ? *)`

### S3 Output
- **Bucket**: `plasmaartifact`
- **Path**: `security_classification/`
- **Files**:
  - `dfEtfTickers.csv` - ETF ticker data
  - `dfStockTickers.csv` - Stock ticker data

## 🔧 Implementation Details

### Data Processing
1. **ETF Tickers**: Fetches securities with `code='ETF'`
2. **Stock Tickers**: Fetches securities with `code='EQS'`
3. **Pagination**: Handles large datasets with pagination
4. **DataFrame Operations**:
   - Sets ticker as index
   - Sorts by ticker symbol
   - Removes duplicate tickers
   - Concatenates multiple pages

### API Integration
- **Authentication**: Uses AWS Secrets Manager for API key
- **Retry Logic**: Enables automatic retries for API calls
- **Error Handling**: Comprehensive error handling and logging

### AWS Services Integration
- **S3**: Uploads CSV files with server-side encryption
- **Secrets Manager**: Retrieves Intrinio API key securely
- **CloudWatch**: Sends custom metrics and logs
- **EventBridge**: Scheduled execution

## 📁 Files

### Core Files
- `getEFTandStockTickers_lambda_handler.py` - Main Lambda function code
- `getEFTandStockTickers.py` - Original script (reference)
- `deploy_getEFTandStockTickers.sh` - Deployment script
- `test_getEFTandStockTickers.py` - Local testing script

### Infrastructure
- `cloudformation-template.yaml` - Updated with new Lambda function
- `.github/workflows/deploy-lambdas.yml` - Updated GitHub Actions workflow

## 🚀 Deployment

### Manual Deployment
```bash
# Make script executable
chmod +x deploy_getEFTandStockTickers.sh

# Deploy the Lambda function
./deploy_getEFTandStockTickers.sh
```

### GitHub Actions Deployment
1. Push code to GitHub repository
2. Go to Actions tab → "Deploy Lambda Functions"
3. Select "Deploy GetEFTandStockTickers" → Run workflow

### Prerequisites
- AWS credentials configured
- S3 bucket `plasmaartifact` exists
- Intrinio API key stored in Secrets Manager as `INTRINIO_API_KEY`
- CloudFormation permissions

## 🧪 Testing

### Local Testing
```bash
# Make test script executable
chmod +x test_getEFTandStockTickers.py

# Run local test
python test_getEFTandStockTickers.py
```

### AWS Testing
```bash
# Test deployed function
aws lambda invoke \
  --function-name GetEFTandStockTickers-prod \
  --payload '{"test": true}' \
  --region us-west-2 \
  test-response.json
```

## 📊 Monitoring

### CloudWatch Metrics
- **Execution Time**: Average execution duration
- **ETF Count**: Number of ETF tickers processed
- **Stock Count**: Number of stock tickers processed
- **Files Uploaded**: Number of files uploaded to S3
- **Errors**: Function execution errors

### CloudWatch Alarms
- **Error Alarm**: Triggers on function errors
- **Duration Alarm**: Triggers if execution exceeds 8 minutes

### Logs
- **Log Group**: `/aws/lambda/GetEFTandStockTickers-{Environment}`
- **Retention**: 30 days
- **Log Level**: INFO, ERROR, DEBUG

## 🔍 Differences from Original Script

### Original Script (`getEFTandStockTickers.py`)
- Runs locally
- Saves files to local filesystem
- No AWS integration
- No scheduling

### Lambda Function (`getEFTandStockTickers_lambda_handler.py`)
- Runs in AWS Lambda
- Uploads files to S3
- Integrated with AWS services
- Scheduled execution
- Error handling and monitoring
- CloudWatch metrics

## 🚨 Troubleshooting

### Common Issues

1. **API Key Errors**
   - Verify `INTRINIO_API_KEY` exists in Secrets Manager
   - Check IAM permissions for Secrets Manager access

2. **S3 Upload Errors**
   - Verify S3 bucket exists and is accessible
   - Check IAM permissions for S3 access

3. **Timeout Errors**
   - Function may timeout with large datasets
   - Consider increasing timeout or memory allocation

4. **Memory Errors**
   - Large datasets may exceed memory limits
   - Consider increasing memory allocation

### Debug Steps
1. Check CloudWatch logs for detailed error messages
2. Verify AWS credentials and permissions
3. Test API connectivity and S3 access
4. Review function configuration and limits

## 📈 Performance

### Expected Performance
- **ETF Tickers**: ~1,000-2,000 records
- **Stock Tickers**: ~10,000-20,000 records
- **Execution Time**: 2-5 minutes typically
- **Memory Usage**: 200-500 MB typically

### Optimization Tips
- Monitor CloudWatch metrics for performance trends
- Adjust memory allocation based on usage patterns
- Consider pagination optimization for very large datasets

## 🔄 Maintenance

### Regular Tasks
- Monitor CloudWatch logs for errors
- Review execution metrics and performance
- Update dependencies as needed
- Test function after any changes

### Updates
- Update Lambda function code via deployment script
- Update CloudFormation template for infrastructure changes
- Update GitHub Actions workflows for CI/CD changes

---

**🎯 Ready to deploy!** Use the deployment script or GitHub Actions to deploy this Lambda function.
