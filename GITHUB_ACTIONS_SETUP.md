# GitHub Actions Setup Guide

This guide will help you set up GitHub Actions for automated deployment of your Lambda functions to AWS.

## 🚀 Quick Setup

### 1. Repository Secrets Configuration

Go to your GitHub repository → Settings → Secrets and variables → Actions, and add the following secrets:

#### Required Secrets:
- `AWS_ACCESS_KEY_ID` - Your AWS access key ID
- `AWS_SECRET_ACCESS_KEY` - Your AWS secret access key
- `NOTIFICATION_EMAIL` - Email for notifications (e.g., admin@example.com)

#### Optional Secrets (for additional environments):
- `AWS_ACCESS_KEY_ID_STAGING` - Staging environment access key
- `AWS_SECRET_ACCESS_KEY_STAGING` - Staging environment secret key
- `AWS_ACCESS_KEY_ID_PROD` - Production environment access key
- `AWS_SECRET_ACCESS_KEY_PROD` - Production environment secret key

### 2. Environment Configuration

Set up GitHub Environments in your repository:

1. Go to Settings → Environments
2. Create the following environments:
   - `test` - For testing Lambda functions
   - `staging` - For staging deployments
   - `prod` - For production deployments

For each environment, configure:
- **Protection rules** (optional): Require reviewers, restrict branches
- **Environment secrets** (if using separate AWS accounts per environment)

### 3. AWS IAM Permissions

Ensure your AWS credentials have the following permissions:

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "cloudformation:*",
                "lambda:*",
                "iam:*",
                "events:*",
                "logs:*",
                "s3:*",
                "secretsmanager:GetSecretValue",
                "sns:*",
                "cloudwatch:*"
            ],
            "Resource": "*"
        }
    ]
}
```

## 📋 Workflow Files

### 1. `deploy-lambdas.yml`
- **Triggers**: Push to main/master, Pull Requests, Manual dispatch
- **Features**:
  - Deploys both Lambda functions
  - Creates/updates CloudFormation stacks
  - Tests deployments automatically
  - Supports multiple environments (dev, staging, prod)
  - Manual deployment with environment selection

### 2. `test-lambdas.yml`
- **Triggers**: Pull Requests, Manual dispatch
- **Features**:
  - Tests existing Lambda functions
  - Validates function responses
  - Safe for testing without deployment

## 🎯 Usage

### Automatic Deployment
- **Push to main/master**: Automatically deploys to production
- **Pull Request**: Runs tests only (no deployment)

### Manual Deployment
1. Go to Actions tab in your repository
2. Select "Deploy Lambda Functions"
3. Click "Run workflow"
4. Choose:
   - Environment (dev/staging/prod)
   - Which functions to deploy
   - Click "Run workflow"

### Manual Testing
1. Go to Actions tab
2. Select "Test Lambda Functions"
3. Click "Run workflow"
4. Choose which functions to test
5. Click "Run workflow"

## 🔧 Customization

### Environment Variables
Modify these in the workflow files:
- `AWS_REGION`: Change to your preferred region
- `S3_BUCKET`: Your S3 bucket name
- `STACK_NAME_INTRI`: Intrinio stack name
- `STACK_NAME_ETF`: ETF/Stock stack name

### Schedule Expressions
Update cron expressions in the workflows:
- Intrinio Data Downloader: `cron(0 9 * * ? *)` (9 AM UTC daily)
- ETF/Stock Tickers: `cron(0 10 * * ? *)` (10 AM UTC daily)

### Notification Settings
Configure email notifications in CloudFormation parameters or add Slack/Discord webhooks.

## 🚨 Troubleshooting

### Common Issues:

1. **AWS Credentials Error**
   - Verify secrets are correctly set
   - Check IAM permissions
   - Ensure region is correct

2. **CloudFormation Stack Errors**
   - Check stack name conflicts
   - Verify S3 bucket exists
   - Review IAM role permissions

3. **Lambda Function Errors**
   - Check Secrets Manager configuration
   - Verify API key is stored correctly
   - Review function logs in CloudWatch

4. **Deployment Package Issues**
   - Ensure all dependencies are in requirements.txt
   - Check Python version compatibility
   - Verify file paths in workflows

### Debug Steps:
1. Check GitHub Actions logs
2. Review CloudFormation events
3. Check Lambda function logs
4. Verify AWS resource status

## 📊 Monitoring

### GitHub Actions
- View deployment status in Actions tab
- Check workflow run logs
- Monitor deployment history

### AWS CloudWatch
- Lambda function logs
- CloudFormation stack events
- Custom metrics and alarms

### S3 Monitoring
- Check uploaded CSV files
- Monitor bucket access logs
- Set up S3 event notifications

## 🔄 CI/CD Best Practices

1. **Branch Protection**: Require PR reviews before merging to main
2. **Environment Separation**: Use different AWS accounts/regions for environments
3. **Secret Rotation**: Regularly rotate AWS credentials
4. **Monitoring**: Set up alerts for failed deployments
5. **Rollback Strategy**: Keep previous versions for quick rollback

## 📝 Next Steps

1. Set up repository secrets
2. Configure environments
3. Test the workflows with a small change
4. Set up monitoring and alerts
5. Document your deployment process

## 🆘 Support

If you encounter issues:
1. Check the troubleshooting section above
2. Review GitHub Actions logs
3. Check AWS CloudFormation/Lambda logs
4. Verify IAM permissions and secrets configuration
