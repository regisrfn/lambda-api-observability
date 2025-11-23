# Lambda Module Outputs

output "lambda_function_arn" {
  description = "ARN da função Lambda"
  value       = aws_lambda_function.api.arn
}

output "lambda_function_name" {
  description = "Nome da função Lambda"
  value       = aws_lambda_function.api.function_name
}

output "lambda_function_invoke_arn" {
  description = "Invoke ARN da função Lambda"
  value       = aws_lambda_function.api.invoke_arn
}

output "lambda_role_arn" {
  description = "ARN da IAM role da Lambda"
  value       = aws_iam_role.lambda_role.arn
}

output "lambda_role_name" {
  description = "Nome da IAM role da Lambda"
  value       = aws_iam_role.lambda_role.name
}
