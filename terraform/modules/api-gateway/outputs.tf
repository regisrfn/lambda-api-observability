# API Gateway Module Outputs

output "api_id" {
  description = "ID da REST API"
  value       = aws_api_gateway_rest_api.api.id
}

output "api_arn" {
  description = "ARN da REST API"
  value       = aws_api_gateway_rest_api.api.arn
}

output "api_execution_arn" {
  description = "Execution ARN da REST API"
  value       = aws_api_gateway_rest_api.api.execution_arn
}

output "api_endpoint" {
  description = "URL do endpoint da API"
  value       = aws_api_gateway_stage.api.invoke_url
}

output "stage_name" {
  description = "Nome do stage"
  value       = aws_api_gateway_stage.api.stage_name
}
