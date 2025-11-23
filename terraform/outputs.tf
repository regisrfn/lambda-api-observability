# Terraform Outputs - Lambda API

output "api_endpoint" {
  description = "URL do endpoint da API"
  value       = module.api_gateway.api_endpoint
}

output "api_id" {
  description = "ID da REST API"
  value       = module.api_gateway.api_id
}

output "lambda_api_function_name" {
  description = "Nome da função Lambda API"
  value       = module.lambda_api.lambda_function_name
}

output "lambda_api_function_arn" {
  description = "ARN da função Lambda API"
  value       = module.lambda_api.lambda_function_arn
}
