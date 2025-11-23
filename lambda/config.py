"""
Configurações centralizadas da aplicação
"""
import os

# DynamoDB Tables (from terraform outputs)
LOGS_TABLE_NAME = os.environ.get('LOGS_TABLE_NAME', 'observability-dev-logs')
METRICS_TABLE_NAME = os.environ.get('METRICS_TABLE_NAME', 'observability-dev-metrics')
PATTERNS_TABLE_NAME = os.environ.get('PATTERNS_TABLE_NAME', 'observability-dev-patterns')
SERVICES_TABLE_NAME = os.environ.get('SERVICES_TABLE_NAME', 'observability-dev-services')

# AWS - AWS_REGION is automatically set by Lambda runtime, use AWS_DEFAULT_REGION as fallback
AWS_REGION = os.environ.get('AWS_REGION', os.environ.get('AWS_DEFAULT_REGION', 'sa-east-1'))

# CORS
CORS_ORIGIN = os.environ.get('CORS_ORIGIN', '*')

# CloudWatch Logs
DEFAULT_LOG_GROUP_PREFIX = '/aws/lambda/'
DEFAULT_QUERY_LIMIT = 10000
CLOUDWATCH_LOG_GROUP = os.environ.get('CLOUDWATCH_LOG_GROUP', '/aws/lambda/observability-api')

