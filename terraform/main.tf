# Lambda API Observability - Query/Read Only
# Independente: apenas expõe API para queries de logs, métricas, patterns e services

terraform {
  required_version = ">= 1.13.5"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.20.0"
    }
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = var.project_name
      Environment = var.environment
      ManagedBy   = "Terraform"
      Component   = "lambda-api"
    }
  }
}

# ============ Data Sources ============

# Get DynamoDB tables from infra-observability
data "aws_dynamodb_table" "logs" {
  name = "${var.project_name}-${var.environment}-logs"
}

data "aws_dynamodb_table" "metrics" {
  name = "${var.project_name}-${var.environment}-metrics"
}

data "aws_dynamodb_table" "patterns" {
  name = "${var.project_name}-${var.environment}-patterns"
}

data "aws_dynamodb_table" "services" {
  name = "${var.project_name}-${var.environment}-services"
}

# ============ API Gateway Module ============

module "api_gateway" {
  source = "./modules/api-gateway"

  project_name      = var.project_name
  environment       = var.environment
  lambda_invoke_arn = module.lambda_api.lambda_function_invoke_arn
  cors_origin       = var.cors_origin

  tags = {
    Component = "api-gateway"
  }
}

# ============ Lambda API (Query Only) ============

module "lambda_api" {
  source = "./modules/lambda"

  project_name    = var.project_name
  environment     = var.environment
  lambda_zip_path = "${path.module}/build/lambda-api.zip"
  aws_region      = var.aws_region

  # DynamoDB tables (read-only)
  logs_table_name     = data.aws_dynamodb_table.logs.name
  logs_table_arn      = data.aws_dynamodb_table.logs.arn
  metrics_table_name  = data.aws_dynamodb_table.metrics.name
  metrics_table_arn   = data.aws_dynamodb_table.metrics.arn
  patterns_table_name = data.aws_dynamodb_table.patterns.name
  patterns_table_arn  = data.aws_dynamodb_table.patterns.arn
  services_table_name = data.aws_dynamodb_table.services.name
  services_table_arn  = data.aws_dynamodb_table.services.arn

  # Configuration
  cors_origin               = var.cors_origin
  api_gateway_execution_arn = module.api_gateway.api_execution_arn

  tags = {
    Component = "lambda-api"
  }
}
