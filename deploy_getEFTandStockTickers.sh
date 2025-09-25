#!/bin/bash

# Deployment script for GetEFTandStockTickers Lambda function
# This script deploys the Lambda function based on getEFTandStockTickers.py

set -e

# Configuration
STACK_NAME="get-eft-stock-tickers-downloader"
REGION="us-west-2"
S3_BUCKET_NAME="plasmaartifact"
SCHEDULE_EXPRESSION="cron(0 11 * * ? *)"  # 11 AM UTC daily
ENVIRONMENT="prod"
NOTIFICATION_EMAIL="admin@example.com"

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
    
    # Check if AWS credentials are configured
    if ! aws sts get-caller-identity &> /dev/null; then
        print_error "AWS credentials are not configured. Please run 'aws configure' or set environment variables."
        exit 1
    fi
    
    print_success "AWS CLI is configured"
}

# Function to create deployment package
create_deployment_package() {
    print_status "Creating deployment package..."
    
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    TEMP_DIR=$(mktemp -d)
    cd "$TEMP_DIR"
    
    # Copy Lambda function code
    cp "$SCRIPT_DIR/getEFTandStockTickers_lambda_handler.py" .
    
    # Install dependencies
    pip install -r "$SCRIPT_DIR/requirements.txt" -t . --quiet
    
    # Create deployment package
    zip -r "$SCRIPT_DIR/get-eft-stock-tickers-deployment-package.zip" . -q
    
    # Clean up
    cd "$SCRIPT_DIR"
    rm -rf "$TEMP_DIR"
    
    print_success "Deployment package created: get-eft-stock-tickers-deployment-package.zip"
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
    
    # Deploy/update stack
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
    
    # Wait for stack operation to complete
    print_status "Waiting for stack operation to complete..."
    aws cloudformation wait stack-$OPERATION-complete \
        --stack-name "$STACK_NAME" \
        --region "$REGION"
    
    print_success "CloudFormation stack $OPERATION completed"
}

# Function to update Lambda function code
update_lambda_code() {
    print_status "Updating Lambda function code..."
    
    # Get function name from CloudFormation stack
    LAMBDA_FUNCTION_NAME=$(aws cloudformation describe-stacks \
        --stack-name "$STACK_NAME" \
        --region "$REGION" \
        --query 'Stacks[0].Outputs[?OutputKey==`GetEFTandStockTickersFunctionName`].OutputValue' \
        --output text)
    
    if [ -z "$LAMBDA_FUNCTION_NAME" ]; then
        print_error "Could not find Lambda function name in CloudFormation stack"
        exit 1
    fi
    
    print_status "Updating function: $LAMBDA_FUNCTION_NAME"
    
    # Update function code
    aws lambda update-function-code \
        --function-name "$LAMBDA_FUNCTION_NAME" \
        --zip-file fileb://get-eft-stock-tickers-deployment-package.zip \
        --region "$REGION"
    
    print_success "Lambda function code updated"
}

# Function to test deployment
test_deployment() {
    print_status "Testing Lambda function..."
    
    # Get function name from CloudFormation stack
    LAMBDA_FUNCTION_NAME=$(aws cloudformation describe-stacks \
        --stack-name "$STACK_NAME" \
        --region "$REGION" \
        --query 'Stacks[0].Outputs[?OutputKey==`GetEFTandStockTickersFunctionName`].OutputValue' \
        --output text)
    
    if [ -z "$LAMBDA_FUNCTION_NAME" ]; then
        print_error "Could not find Lambda function name in CloudFormation stack"
        exit 1
    fi
    
    print_status "Testing function: $LAMBDA_FUNCTION_NAME"
    
    # Test the function
    aws lambda invoke \
        --function-name "$LAMBDA_FUNCTION_NAME" \
        --payload '{"test": true}' \
        --region "$REGION" \
        get-eft-stock-tickers-test-response.json
    
    # Check response
    if [ -f get-eft-stock-tickers-test-response.json ]; then
        print_success "Lambda function test completed"
        echo "Response:"
        cat get-eft-stock-tickers-test-response.json
        rm -f get-eft-stock-tickers-test-response.json
    else
        print_error "Lambda function test failed"
        exit 1
    fi
}

# Function to display stack outputs
show_outputs() {
    print_status "Stack outputs:"
    aws cloudformation describe-stacks \
        --stack-name "$STACK_NAME" \
        --region "$REGION" \
        --query 'Stacks[0].Outputs[*].[OutputKey,OutputValue]' \
        --output table
}

# Function to clean up
cleanup() {
    print_status "Cleaning up temporary files..."
    rm -f get-eft-stock-tickers-deployment-package.zip
    rm -f get-eft-stock-tickers-test-response.json
    print_success "Cleanup completed"
}

# Main function
main() {
    print_status "Starting deployment of GetEFTandStockTickers Lambda function..."
    print_status "Stack name: $STACK_NAME"
    print_status "Region: $REGION"
    print_status "S3 bucket: $S3_BUCKET_NAME"
    print_status "Schedule: $SCHEDULE_EXPRESSION"
    print_status "Environment: $ENVIRONMENT"
    
    # Set AWS profile for deployment
    export AWS_PROFILE=AdministratorAccess-636062922651
    
    # Check prerequisites
    check_aws_cli
    
    # Create deployment package
    create_deployment_package
    
    # Deploy stack
    deploy_stack
    
    # Update Lambda code
    update_lambda_code
    
    # Test deployment
    test_deployment
    
    # Show outputs
    show_outputs
    
    # Cleanup
    cleanup
    
    print_success "Deployment completed successfully!"
    print_status "Lambda function will run daily at 11 AM UTC"
    print_status "Check CloudWatch logs for execution details"
}

# Run main function
main "$@"
