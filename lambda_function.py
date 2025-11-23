"""AWS Lambda handler for Observability API."""

from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import json

from aws_lambda_powertools import Logger
from aws_lambda_powertools.event_handler import APIGatewayRestResolver, Response, CORSConfig
from aws_lambda_powertools.event_handler.exceptions import BadRequestError, NotFoundError

# Domain
from domain.entities.log_entry import LogEntry, LogLevel, LogStatus
from domain.entities import PatternType

# Use Cases
from application.use_cases import (
    QueryLogsUseCase,
    AggregateMetricsUseCase,
    DetectPatternsUseCase
)
from application.use_cases.query_logs_use_case import QueryLogsRequest
from application.use_cases.aggregate_metrics_use_case import (
    AggregateMetricsRequest,
    MetricType,
    AggregationPeriod
)
from application.use_cases.detect_patterns_use_case import (
    DetectPatternsRequest
)

# Infrastructure
from infrastructure.adapters import DynamoDBRepository, CloudWatchRepository
from config import CORS_ORIGIN

# Initialize
logger = Logger()

# Configure CORS
cors_config = CORSConfig(allow_origin=CORS_ORIGIN, max_age=300)
app = APIGatewayRestResolver(cors=cors_config)

# Initialize repositories (singleton pattern)
dynamodb_repo = DynamoDBRepository()
cloudwatch_repo = CloudWatchRepository()

# Initialize use cases
query_logs_use_case = QueryLogsUseCase(dynamodb_repo)
aggregate_metrics_use_case = AggregateMetricsUseCase(dynamodb_repo, dynamodb_repo)
detect_patterns_use_case = DetectPatternsUseCase(dynamodb_repo, dynamodb_repo, dynamodb_repo)


@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "observability-api"}


# ============ LOG INGESTION REMOVED ============
# Log ingestion now handled by separate Lambda listening to SNS
# Applications should publish logs to SNS topic instead of POST to API


@app.get("/logs/query")
def query_logs():
    """Query logs with filters.
    
    Query params:
    - service_name (required): Service identifier
    - start_time (required): ISO format datetime
    - end_time (required): ISO format datetime
    - level (optional): Log level filter
    - status (optional): Status filter
    - endpoint (optional): Endpoint filter
    - limit (optional): Max results (default 100)
    """
    try:
        params = app.current_event.query_string_parameters or {}
        
        # Parse parameters
        service_name = params.get("service_name")
        if not service_name:
            raise BadRequestError("service_name is required")
        
        start_time = _parse_datetime(params.get("start_time"))
        end_time = _parse_datetime(params.get("end_time"))
        
        if not start_time or not end_time:
            raise BadRequestError("start_time and end_time are required (ISO format)")
        
        # Optional filters
        level = LogLevel(params["level"]) if params.get("level") else None
        status = LogStatus(params["status"]) if params.get("status") else None
        endpoint = params.get("endpoint")
        limit = int(params.get("limit", 100))
        
        # Execute use case
        request = QueryLogsRequest(
            service_name=service_name,
            start_time=start_time,
            end_time=end_time,
            level=level,
            status=status,
            endpoint=endpoint,
            limit=limit
        )
        
        response = query_logs_use_case.execute(request)
        
        return {
            "logs": [log.to_dict() for log in response.logs],
            "count": response.count,
            "next_token": response.next_token
        }
        
    except ValueError as e:
        raise BadRequestError(str(e))
    except Exception as e:
        logger.exception("Error querying logs")
        raise


@app.get("/metrics")
def get_metrics():
    """Get aggregated metrics.
    
    Query params:
    - service_name (required): Service identifier
    - start_time (required): ISO format datetime
    - end_time (required): ISO format datetime
    - metric_type (required): count|avg_duration|error_rate|p95_duration|p99_duration
    - period (optional): 1m|5m|15m|1h|1d (default 5m)
    - endpoint (optional): Endpoint filter
    """
    try:
        params = app.current_event.query_string_parameters or {}
        
        # Parse parameters
        service_name = params.get("service_name")
        if not service_name:
            raise BadRequestError("service_name is required")
        
        start_time = _parse_datetime(params.get("start_time"))
        end_time = _parse_datetime(params.get("end_time"))
        
        if not start_time or not end_time:
            raise BadRequestError("start_time and end_time are required (ISO format)")
        
        metric_type_str = params.get("metric_type")
        if not metric_type_str:
            raise BadRequestError("metric_type is required")
        
        metric_type = MetricType(metric_type_str)
        period = AggregationPeriod(params.get("period", "5m"))
        endpoint = params.get("endpoint")
        
        # Execute use case
        request = AggregateMetricsRequest(
            service_name=service_name,
            start_time=start_time,
            end_time=end_time,
            metric_type=metric_type,
            period=period,
            endpoint=endpoint
        )
        
        response = aggregate_metrics_use_case.execute(request)
        
        return {
            "service_name": response.service_name,
            "metric_type": response.metric_type.value,
            "period": response.period.value,
            "data_points": [
                {
                    "timestamp": dp.timestamp.isoformat(),
                    "value": dp.value,
                    "count": dp.count
                }
                for dp in response.data_points
            ],
            "total_count": response.total_count
        }
        
    except ValueError as e:
        raise BadRequestError(str(e))
    except Exception as e:
        logger.exception("Error getting metrics")
        raise


@app.get("/patterns")
def detect_patterns():
    """Detect anomaly patterns.
    
    Query params:
    - service_name (required): Service identifier
    - lookback_minutes (optional): Minutes to analyze (default 30)
    - pattern_types (optional): Comma-separated pattern types to detect
    """
    try:
        params = app.current_event.query_string_parameters or {}
        
        # Parse parameters
        service_name = params.get("service_name")
        if not service_name:
            raise BadRequestError("service_name is required")
        
        lookback_minutes = int(params.get("lookback_minutes", 30))
        
        pattern_types = None
        if params.get("pattern_types"):
            pattern_types = [
                PatternType(pt.strip())
                for pt in params["pattern_types"].split(",")
            ]
        
        # Execute use case
        request = DetectPatternsRequest(
            service_name=service_name,
            lookback_minutes=lookback_minutes,
            pattern_types=pattern_types
        )
        
        response = detect_patterns_use_case.execute(request)
        
        return {
            "patterns": [
                {
                    "pattern_type": p.pattern_type.value,
                    "severity": p.severity.value,
                    "service_name": p.service_name,
                    "detected_at": p.detected_at.isoformat(),
                    "description": p.description,
                    "affected_endpoint": p.affected_endpoint,
                    "baseline_value": p.baseline_value,
                    "current_value": p.current_value,
                    "threshold": p.threshold
                }
                for p in response.patterns
            ],
            "analyzed_period_minutes": response.analyzed_period_minutes
        }
        
    except ValueError as e:
        raise BadRequestError(str(e))
    except Exception as e:
        logger.exception("Error detecting patterns")
        raise


@app.get("/patterns/history")
def get_patterns_history():
    """Get historical detected patterns.
    
    Query params:
    - service_name (required): Service identifier
    - start_time (required): ISO format datetime
    - end_time (required): ISO format datetime
    - severity (optional): low|medium|high|critical
    """
    try:
        params = app.current_event.query_string_parameters or {}
        
        # Parse parameters
        service_name = params.get("service_name")
        if not service_name:
            raise BadRequestError("service_name is required")
        
        start_time = _parse_datetime(params.get("start_time"))
        end_time = _parse_datetime(params.get("end_time"))
        
        if not start_time or not end_time:
            raise BadRequestError("start_time and end_time are required (ISO format)")
        
        severity = params.get("severity")
        
        # Query patterns
        patterns = dynamodb_repo.query_patterns(
            service_name=service_name,
            start_time=start_time,
            end_time=end_time,
            severity=severity
        )
        
        return {
            "patterns": patterns,
            "count": len(patterns)
        }
        
    except ValueError as e:
        raise BadRequestError(str(e))
    except Exception as e:
        logger.exception("Error getting patterns history")
        raise


@app.get("/services")
def list_services():
    """List all registered services with statistics.
    
    Query params:
    - status (optional): Filter by status (active, inactive, pending)
    
    Returns:
        List of services with metadata and latest metrics
    """
    try:
        params = app.current_event.query_string_parameters or {}
        status_filter = params.get("status")
        
        # Get services from repository
        if status_filter:
            from domain.entities.service import ServiceStatus
            services = dynamodb_repo.get_services_by_status(ServiceStatus(status_filter))
        else:
            services = dynamodb_repo.get_all_services()
        
        # Convert to dict and enrich with latest metrics (optional)
        services_data = []
        for service in services:
            service_dict = service.to_dict()
            
            # Optionally fetch latest error rate metric
            try:
                metrics = dynamodb_repo.query_metrics(
                    service_name=service.service_name,
                    metric_type="error_rate",
                    start_time=datetime.utcnow() - timedelta(hours=1),
                    end_time=datetime.utcnow()
                )
                if metrics:
                    service_dict['latest_error_rate'] = metrics[0].value
            except Exception as e:
                logger.debug(f"Could not fetch metrics for {service.service_name}: {e}")
                service_dict['latest_error_rate'] = None
            
            services_data.append(service_dict)
        
        return {
            "services": services_data,
            "total": len(services_data)
        }
        
    except ValueError as e:
        raise BadRequestError(str(e))
    except Exception as e:
        logger.exception("Error listing services")
        raise


def _parse_datetime(dt_str: Optional[str]) -> Optional[datetime]:
    """Parse ISO format datetime string.
    
    Args:
        dt_str: ISO format datetime string
        
    Returns:
        datetime object or None
    """
    if not dt_str:
        return None
    
    try:
        return datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
    except (ValueError, AttributeError):
        raise BadRequestError(f"Invalid datetime format: {dt_str} (use ISO format)")


@logger.inject_lambda_context
def lambda_handler(event, context):
    """Lambda handler entry point."""
    return app.resolve(event, context)

