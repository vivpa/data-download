# Intrinio Data Downloader & ETF/Stock Tickers

This project contains two AWS Lambda functions:
1. **Intrinio Data Downloader** - Downloads Wall Street Horizons data from the Intrinio API
2. **GetEFTandStockTickers** - Downloads ETF and stock ticker data from Intrinio API (based on original script)

All functions automatically extract ZIP files and upload CSV contents to S3, with automated deployment via GitHub Actions.

## Features

### Intrinio Data Downloader
- Downloads **Wall Street Horizons - Earnings Records**
- Downloads **Wall Street Horizons - Dividend Records**
- Automatically extracts ZIP files
- Uploads CSV files to S3
- Runs daily at 9 AM UTC

### ETF/Stock Tickers Downloader
- Downloads all ETF and stock tickers from Intrinio API
- Generates separate CSV files: `dfEtfTickers.csv` and `dfStockTickers.csv`
- Uploads to S3 bucket
- Runs daily at 10 AM UTC

### GetEFTandStockTickers (Original Script Implementation)
- Based on the original `getEFTandStockTickers.py` script
- Downloads ETF tickers (code='ETF') and stock tickers (code='EQS')
- Uses pandas DataFrames for data processing
- Generates CSV files: `dfEtfTickers.csv` and `dfStockTickers.csv`
- Runs daily at 11 AM UTC

### GitHub Actions CI/CD
- Automated deployment on push to main branch
- Manual deployment with environment selection
- Automated testing and code quality checks
- Scheduled health checks

## Prerequisites

1. **Python 3.9+**
2. **AWS Account** with S3, Lambda, CloudFormation access
3. **AWS Credentials** configured (via AWS CLI, environment variables, or IAM role)
4. **Intrinio API Key** stored in AWS Secrets Manager as `INTRINIO_API_KEY`
5. **GitHub Repository** for CI/CD deployment

## Quick Start with GitHub Actions

### 1. Set up GitHub Repository Secrets
Go to your repository → Settings → Secrets and variables → Actions, and add:
- `AWS_ACCESS_KEY_ID` - Your AWS access key ID
- `AWS_SECRET_ACCESS_KEY` - Your AWS secret access key  
- `NOTIFICATION_EMAIL` - Email for notifications

### 2. Deploy via GitHub Actions
1. Push code to your main branch
2. Go to Actions tab → "Deploy Lambda Functions"
3. Click "Run workflow" → Select environment → Run

### 3. Manual Deployment (Alternative)
```bash
# Deploy Intrinio Data Downloader
./deploy.sh

# Deploy ETF/Stock Tickers
./deploy_etf_stock_tickers.sh

# Deploy GetEFTandStockTickers
./deploy_getEFTandStockTickers.sh
```

## Local Development

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Configure AWS credentials:
```bash
aws configure
# or set environment variables
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_DEFAULT_REGION=us-west-2
```

## Configuration

### Quick Setup

Run the configuration script:
```bash
python setup_config.py
```

This will prompt you for:
- S3 bucket name
- AWS region (defaults to us-east-1)

### Manual Setup

Edit `download_and_upload_to_s3.py` and update these variables:
```python
S3_BUCKET = 'your-s3-bucket-name'  # Replace with your S3 bucket name
AWS_REGION = 'us-east-1'  # Replace with your preferred AWS region
```

## Usage

1. **Run the script:**
   ```bash
   python download_and_upload_to_s3.py
   ```

2. **The script will:**
   - Connect to Intrinio API
   - Find the target datasets
   - Download ZIP files
   - Extract contents
   - Upload to S3 with organized structure

## S3 Structure

Files are uploaded to S3 with the following structure:
```
s3://plasmaartifact/
└── security_classification/
    ├── [earnings CSV files]
    └── [dividend CSV files]
```

## Output Example

```
🚀 Starting Intrinio data download and S3 upload process...
📊 Target datasets:
   - Wall Street Horizons - Earnings Records
   - Wall Street Horizons - Dividend Records
☁️  S3 bucket: plasmaartifact
🌍 AWS region: us-west-2

🔍 Fetching available datasets...
✅ Found dataset: Wall Street Horizons - Earnings Records
✅ Found dataset: Wall Street Horizons - Dividend Records

🔄 Processing: Wall Street Horizons - Earnings Records
   Dataset ID: bdt_Kz5pOX
   Files: 2
📥 Downloading wsh_earnings.zip...
✅ Downloaded: wsh_earnings.zip (704,280 bytes)
📦 Extracting wsh_earnings.zip...
  ✅ Extracted: earnings_data.csv
☁️  Uploading earnings_data.csv to S3...
✅ Uploaded: s3://plasmaartifact/security_classification/earnings_data.csv

🎉 Process completed successfully!
📊 Processed 2 datasets
📁 Uploaded 4 files to S3
```

## Error Handling

The script includes comprehensive error handling for:
- API connection issues
- Download failures
- ZIP extraction problems
- S3 upload errors
- AWS credential issues

## Project Structure

```
├── .github/workflows/          # GitHub Actions workflows
│   ├── deploy-lambdas.yml      # Main deployment workflow
│   ├── test-lambdas.yml        # Testing workflow
│   ├── code-quality.yml       # Code quality checks
│   └── scheduled-tests.yml     # Scheduled health checks
├── aws_lambda_handler.py       # Intrinio Data Downloader Lambda
├── getEFTandStockTickers_lambda_handler.py  # GetEFTandStockTickers Lambda
├── cloudformation-template.yaml # AWS infrastructure template
├── deploy.sh                   # Manual deployment script (Intrinio)
├── deploy_getEFTandStockTickers.sh # Manual deployment script (GetEFTandStockTickers)
├── test_getEFTandStockTickers.py # Test script for GetEFTandStockTickers
├── requirements.txt            # Python dependencies
├── README.md                   # This documentation
├── DEPLOYMENT_GUIDE.md         # Detailed deployment guide
└── GITHUB_ACTIONS_SETUP.md     # GitHub Actions setup guide
```

## Troubleshooting

### AWS Credentials Error
```
❌ AWS credentials not found. Please configure your AWS credentials.
```
**Solution:** Configure AWS credentials using one of the methods in the Prerequisites section.

### S3 Bucket Not Found
```
❌ S3 bucket 'your-bucket' not found.
```
**Solution:** Create the S3 bucket or update the bucket name in the configuration.

### API Key Issues
```
❌ Error getting bulk download links: [error details]
```
**Solution:** Verify the Intrinio API key is valid and has access to bulk downloads.

## Security Notes

- The script uses server-side encryption (AES256) for S3 uploads
- API keys are embedded in the script (consider using environment variables for production)
- Temporary files are automatically cleaned up
- No sensitive data is logged to console

## Support

For issues with:
- **Intrinio API**: Contact Intrinio support
- **AWS/S3**: Check AWS documentation and credentials
- **Script issues**: Check Python version and dependencies
