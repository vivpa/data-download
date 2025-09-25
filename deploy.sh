#!/bin/bash

# Intrinio Data Downloader - AWS Deployment Script
# This script deploys the Lambda function and supporting infrastructure

set -e

# Configuration
STACK_NAME="intrinio-data-downloader"
REGION="us-west-2"
ENVIRONMENT="prod"
S3_BUCKET_NAME="plasmaartifact"
NOTIFICATION_EMAIL="admin@example.com"
SCHEDULE_EXPRESSION="cron(0 9 * * ? *)"  # Daily at 9 AM UTC

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if AWS CLI is installed and configured
check_aws_cli() {
    if ! command -v aws &> /dev/null; then
        print_error "AWS CLI is not installed. Please install it first."
        exit 1
    fi
    
    if ! aws sts get-caller-identity &> /dev/null; then
        print_error "AWS CLI is not configured. Please run 'aws configure' first."
        exit 1
    fi
    
    print_success "AWS CLI is installed and configured"
}

# Function to check if required files exist
check_files() {
    local required_files=(
        "aws_lambda_handler.py"
        "cloudformation-template.yaml"
        "requirements.txt"
    )
    
    for file in "${required_files[@]}"; do
        if [[ ! -f "$file" ]]; then
            print_error "Required file $file not found"
            exit 1
        fi
    done
    
    print_success "All required files found"
}

# Function to create deployment package
create_deployment_package() {
    print_status "Creating deployment package..."
    
    # Get the directory where the script is located
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    
    # Create temporary directory
    TEMP_DIR=$(mktemp -d)
    cd "$TEMP_DIR"
    
    # Copy Lambda function code
    cp "$SCRIPT_DIR/aws_lambda_handler.py" .
    
    # Install dependencies
    pip install -r "$SCRIPT_DIR/requirements.txt" -t . --quiet
    
    # Create ZIP file
    zip -r "$SCRIPT_DIR/lambda-deployment-package.zip" . -q
    
    # Clean up
    cd "$SCRIPT_DIR"
    rm -rf "$TEMP_DIR"
    
    print_success "Deployment package created: lambda-deployment-package.zip"
}

# Function to deploy CloudFormation stack
deploy_stack() {
    print_status "Deploying CloudFormation stack..."
    
    # Check if stack exists
    if aws cloudformation describe-stacks --stack-name "$STACK_NAME" --region "$REGION" &> /dev/null; then
        print_status "Stack exists, updating..."
        OPERATION="update-stack"
    else
        print_status "Stack does not exist, creating..."
        OPERATION="create-stack"
    fi
    
    # Deploy stack
    aws cloudformation $OPERATION \
        --stack-name "$STACK_NAME" \
        --template-body file://cloudformation-template.yaml \
        --parameters \
            ParameterKey=S3BucketName,ParameterValue="$S3_BUCKET_NAME" \
            ParameterKey=ScheduleExpression,ParameterValue="$SCHEDULE_EXPRESSION" \
            ParameterKey=Environment,ParameterValue="$ENVIRONMENT" \
            ParameterKey=NotificationEmail,ParameterValue="$NOTIFICATION_EMAIL" \
        --capabilities CAPABILITY_NAMED_IAM \
        --region "$REGION" \
        --output table
    
    print_status "Waiting for stack deployment to complete..."
    aws cloudformation wait stack-$([ "$OPERATION" = "create-stack" ] && echo "create" || echo "update")-complete \
        --stack-name "$STACK_NAME" \
        --region "$REGION"
    
    print_success "CloudFormation stack deployed successfully"
}

# Function to update Lambda function code
update_lambda_code() {
    print_status "Updating Lambda function code..."
    
    # Get Lambda function name from CloudFormation output
    LAMBDA_FUNCTION_NAME=$(aws cloudformation describe-stacks \
        --stack-name "$STACK_NAME" \
        --region "$REGION" \
        --query 'Stacks[0].Outputs[?OutputKey==`IntrinioDataDownloaderFunctionName`].OutputValue' \
        --output text)
    
    if [[ -z "$LAMBDA_FUNCTION_NAME" ]]; then
        print_error "Could not find Lambda function name in CloudFormation outputs"
        exit 1
    fi
    
    # Update function code
    aws lambda update-function-code \
        --function-name "$LAMBDA_FUNCTION_NAME" \
        --zip-file fileb://lambda-deployment-package.zip \
        --region "$REGION" \
        --output table
    
    print_success "Lambda function code updated"
}

# Function to test the deployment
test_deployment() {
    print_status "Testing deployment..."
    
    # Get Lambda function name
    LAMBDA_FUNCTION_NAME=$(aws cloudformation describe-stacks \
        --stack-name "$STACK_NAME" \
        --region "$REGION" \
        --query 'Stacks[0].Outputs[?OutputKey==`IntrinioDataDownloaderFunctionName`].OutputValue' \
        --output text)
    
    # Invoke function
    print_status "Invoking Lambda function for testing..."
    aws lambda invoke \
        --function-name "$LAMBDA_FUNCTION_NAME" \
        --payload '{"test": true}' \
        --region "$REGION" \
        response.json
    
    # Check response
    if [[ -f "response.json" ]]; then
        print_success "Lambda function invoked successfully"
        echo "Response:"
        cat response.json | jq .
        rm response.json
    else
        print_error "Lambda function invocation failed"
        exit 1
    fi
}

# Function to show deployment information
show_deployment_info() {
    print_status "Deployment Information:"
    echo "========================"
    
    # Get stack outputs
    aws cloudformation describe-stacks \
        --stack-name "$STACK_NAME" \
        --region "$REGION" \
        --query 'Stacks[0].Outputs' \
        --output table
    
    echo ""
    print_status "Next Steps:"
    echo "1. Check the SNS subscription email and confirm subscription"
    echo "2. Monitor CloudWatch logs for the first execution"
    echo "3. Set up additional monitoring and alerting as needed"
    echo "4. Test the daily schedule by checking S3 bucket after the scheduled time"
}

# Function to clean up deployment package
cleanup() {
    if [[ -f "lambda-deployment-package.zip" ]]; then
        rm lambda-deployment-package.zip
        print_status "Cleaned up deployment package"
    fi
}

# Main execution
main() {
    echo "🚀 Intrinio Data Downloader - AWS Deployment"
    echo "============================================="
    
    # Note: Intrinio API key is retrieved from AWS Secrets Manager
    print_status "Using Intrinio API key from AWS Secrets Manager (secret name: INTRINIO_API_KEY)"
    
    # Run checks and deployment
    check_aws_cli
    check_files
    create_deployment_package
    deploy_stack
    update_lambda_code
    test_deployment
    show_deployment_info
    cleanup
    
    print_success "Deployment completed successfully! 🎉"
}

# Handle script interruption
trap cleanup EXIT

# Run main function
main "$@"
