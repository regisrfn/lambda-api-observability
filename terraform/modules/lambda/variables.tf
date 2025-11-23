# Lambda Module Variables

variable "project_name" {
  description = "Nome do projeto"
  type        = string
}

variable "environment" {
  description = "Ambiente (dev, staging, prod)"
  type        = string
}

variable "lambda_zip_path" {
  description = "Path to Lambda deployment package"
  type        = string
}

variable "logs_table_name" {
  description = "Nome da tabela DynamoDB de logs"
  type        = string
}

variable "logs_table_arn" {
  description = "ARN da tabela DynamoDB de logs"
  type        = string
}

variable "metrics_table_name" {
  description = "Nome da tabela DynamoDB de metrics"
  type        = string
}

variable "metrics_table_arn" {
  description = "ARN da tabela DynamoDB de metrics"
  type        = string
}

variable "patterns_table_name" {
  description = "Nome da tabela DynamoDB de patterns"
  type        = string
}

variable "patterns_table_arn" {
  description = "ARN da tabela DynamoDB de patterns"
  type        = string
}

variable "services_table_name" {
  description = "Nome da tabela DynamoDB de services"
  type        = string
}

variable "services_table_arn" {
  description = "ARN da tabela DynamoDB de services"
  type        = string
}

variable "aws_region" {
  description = "AWS region"
  type        = string
}

variable "cors_origin" {
  description = "CORS allowed origin"
  type        = string
  default     = "*"
}

variable "api_gateway_execution_arn" {
  description = "API Gateway execution ARN for Lambda permission"
  type        = string
}

variable "tags" {
  description = "Tags para os recursos"
  type        = map(string)
  default     = {}
}
