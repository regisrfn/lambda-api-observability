"""DynamoDB Repository - Infrastructure Layer."""

import boto3
from boto3.dynamodb.conditions import Key, Attr
from datetime import datetime
from typing import List, Optional, Dict, Any
from decimal import Decimal

from domain.entities.log_entry import LogEntry, LogLevel, LogStatus
from domain.entities.service import Service, ServiceStatus
from domain.entities import MetricDataPoint, DetectedPattern
from application.ports.output import (
    ILogRepository, 
    IMetricsRepository, 
    IPatternsRepository,
    IServiceRepository
)
from config import (
    LOGS_TABLE_NAME,
    METRICS_TABLE_NAME,
    PATTERNS_TABLE_NAME,
    SERVICES_TABLE_NAME,
    AWS_REGION
)


class DynamoDBRepository(ILogRepository, IMetricsRepository, IPatternsRepository, IServiceRepository):
    """Repository for DynamoDB operations.
    
    Implements all four interfaces (logs, metrics, patterns, services)
    since they all use the same DynamoDB infrastructure.
    """
    
    def __init__(self):
        """Initialize DynamoDB client."""
        self.dynamodb = boto3.resource('dynamodb', region_name=AWS_REGION)
        self.logs_table = self.dynamodb.Table(LOGS_TABLE_NAME)
        self.metrics_table = self.dynamodb.Table(METRICS_TABLE_NAME)
        self.patterns_table = self.dynamodb.Table(PATTERNS_TABLE_NAME)
        self.services_table = self.dynamodb.Table(SERVICES_TABLE_NAME)
    
    # ============ LOGS OPERATIONS ============
    
    def put_log(self, log_entry: LogEntry) -> None:
        """Store log entry in DynamoDB.
        
        Args:
            log_entry: Log entry to store
        """
        item = log_entry.to_dynamodb_item()
        self.logs_table.put_item(Item=item)
    
    def get_log(self, service_name: str, timestamp: str) -> Optional[LogEntry]:
        """Get specific log entry.
        
        Args:
            service_name: Service identifier
            timestamp: ISO format timestamp
            
        Returns:
            LogEntry if found, None otherwise
        """
        response = self.logs_table.get_item(
            Key={
                'PK': f'SERVICE#{service_name}',
                'SK': f'LOG#{timestamp}'
            }
        )
        
        if 'Item' in response:
            return LogEntry.from_dict(self._convert_decimals(response['Item']))
        return None
    
    def query_logs(
        self,
        service_name: str,
        start_time: datetime,
        end_time: datetime,
        level: Optional[LogLevel] = None,
        status: Optional[LogStatus] = None,
        endpoint: Optional[str] = None,
        limit: int = 100
    ) -> List[LogEntry]:
        """Query logs with filters.
        
        Args:
            service_name: Service identifier
            start_time: Start of time range
            end_time: End of time range
            level: Optional log level filter
            status: Optional status filter
            endpoint: Optional endpoint filter
            limit: Maximum number of results
            
        Returns:
            List of log entries
        """
        # Use GSI if filtering by level or status
        if level:
            return self._query_logs_by_level(
                service_name, start_time, end_time, level, limit
            )
        elif status:
            return self._query_logs_by_status(
                service_name, start_time, end_time, status, limit
            )
        else:
            return self._query_logs_by_time(
                service_name, start_time, end_time, endpoint, limit
            )
    
    def _query_logs_by_time(
        self,
        service_name: str,
        start_time: datetime,
        end_time: datetime,
        endpoint: Optional[str],
        limit: int
    ) -> List[LogEntry]:
        """Query logs by time range using main table."""
        key_condition = Key('PK').eq(f'SERVICE#{service_name}') & \
                       Key('SK').between(
                           f'LOG#{start_time.isoformat()}',
                           f'LOG#{end_time.isoformat()}'
                       )
        
        filter_expression = None
        if endpoint:
            filter_expression = Attr('endpoint').eq(endpoint)
        
        query_params = {
            'KeyConditionExpression': key_condition,
            'Limit': limit,
            'ScanIndexForward': False  # Most recent first
        }
        
        if filter_expression:
            query_params['FilterExpression'] = filter_expression
        
        response = self.logs_table.query(**query_params)
        
        return [
            LogEntry.from_dict(self._convert_decimals(item))
            for item in response.get('Items', [])
        ]
    
    def _query_logs_by_level(
        self,
        service_name: str,
        start_time: datetime,
        end_time: datetime,
        level: LogLevel,
        limit: int
    ) -> List[LogEntry]:
        """Query logs by level using GSI."""
        # GSI uses PK (SERVICE#name) and level as range key
        key_condition = Key('PK').eq(f'SERVICE#{service_name}') & \
                       Key('level').eq(level.value)
        
        # Additional filter for time range since it's not in the key
        filter_expression = Attr('timestamp').between(
            start_time.isoformat(),
            end_time.isoformat()
        )
        
        response = self.logs_table.query(
            IndexName='level-index',
            KeyConditionExpression=key_condition,
            FilterExpression=filter_expression,
            Limit=limit,
            ScanIndexForward=False
        )
        
        return [
            LogEntry.from_dict(self._convert_decimals(item))
            for item in response.get('Items', [])
        ]
    
    def _query_logs_by_status(
        self,
        service_name: str,
        start_time: datetime,
        end_time: datetime,
        status: LogStatus,
        limit: int
    ) -> List[LogEntry]:
        """Query logs by status using GSI."""
        # GSI uses PK (SERVICE#name) and status as range key
        key_condition = Key('PK').eq(f'SERVICE#{service_name}') & \
                       Key('status').eq(status.value)
        
        # Additional filter for time range since it's not in the key
        filter_expression = Attr('timestamp').between(
            start_time.isoformat(),
            end_time.isoformat()
        )
        
        response = self.logs_table.query(
            IndexName='status-index',
            KeyConditionExpression=key_condition,
            FilterExpression=filter_expression,
            Limit=limit,
            ScanIndexForward=False
        )
        
        return [
            LogEntry.from_dict(self._convert_decimals(item))
            for item in response.get('Items', [])
        ]
    
    def batch_put_logs(self, log_entries: List[LogEntry]) -> None:
        """Store multiple log entries in batch.
        
        Args:
            log_entries: List of log entries to store
        """
        with self.logs_table.batch_writer() as batch:
            for log_entry in log_entries:
                item = log_entry.to_dynamodb_item()
                batch.put_item(Item=item)
    
    # ============ METRICS OPERATIONS ============
    
    def put_metric(
        self,
        service_name: str,
        metric_type: str,
        timestamp: datetime,
        value: float,
        metadata: Optional[dict] = None
    ) -> None:
        """Store aggregated metric.
        
        Args:
            service_name: Service identifier
            metric_type: Type of metric
            timestamp: Metric timestamp
            value: Metric value
            metadata: Optional metadata
        """
        item = {
            'PK': f'SERVICE#{service_name}',
            'SK': f'METRIC#{timestamp.isoformat()}#{metric_type}',
            'service_name': service_name,
            'metric_type': metric_type,
            'timestamp': timestamp.isoformat(),
            'value': Decimal(str(value)),
        }
        
        if metadata:
            item.update(self._convert_floats_to_decimals(metadata))
        
        self.metrics_table.put_item(Item=item)
    
    def query_metrics(
        self,
        service_name: str,
        metric_type: str,
        start_time: datetime,
        end_time: datetime,
        period: Optional[str] = None
    ) -> List[MetricDataPoint]:
        """Query aggregated metrics.
        
        Args:
            service_name: Service identifier
            metric_type: Type of metric
            start_time: Start of time range
            end_time: End of time range
            period: Optional aggregation period
            
        Returns:
            List of metric data points
        """
        # Build partition key
        pk = f'SERVICE#{service_name}'
        
        # Build sort key range
        sk_start = f'METRIC#{start_time.isoformat()}'
        sk_end = f'METRIC#{end_time.isoformat()}'
        
        key_condition = Key('PK').eq(pk) & Key('SK').between(sk_start, sk_end)
        
        response = self.metrics_table.query(
            KeyConditionExpression=key_condition,
            ScanIndexForward=True
        )
        
        # Convert to MetricDataPoint objects
        data_points = []
        for item in response.get('Items', []):
            converted = self._convert_decimals(item)
            data_points.append(MetricDataPoint(
                timestamp=datetime.fromisoformat(converted['timestamp']),
                value=float(converted.get('value', 0)),
                count=int(converted.get('count', 0))
            ))
        
        return data_points
    
    # ============ PATTERNS OPERATIONS ============
    
    def put_pattern(self, pattern: DetectedPattern) -> None:
        """Store detected pattern.
        
        Args:
            pattern: Detected pattern to store
        """
        item = {
            'PK': f'SERVICE#{pattern.service_name}',
            'SK': f'PATTERN#{pattern.detected_at.isoformat()}#{pattern.pattern_type.value}',
            'pattern_type': pattern.pattern_type.value,
            'severity': pattern.severity.value,
            'service_name': pattern.service_name,
            'detected_at': pattern.detected_at.isoformat(),
            'description': pattern.description,
        }
        
        if pattern.affected_endpoint:
            item['affected_endpoint'] = pattern.affected_endpoint
        if pattern.baseline_value is not None:
            item['baseline_value'] = Decimal(str(pattern.baseline_value))
        if pattern.current_value is not None:
            item['current_value'] = Decimal(str(pattern.current_value))
        if pattern.threshold is not None:
            item['threshold'] = Decimal(str(pattern.threshold))
        
        self.patterns_table.put_item(Item=item)
    
    def query_patterns(
        self,
        service_name: str,
        start_time: datetime,
        end_time: datetime,
        severity: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Query detected patterns.
        
        Args:
            service_name: Service identifier
            start_time: Start of time range
            end_time: End of time range
            severity: Optional severity filter
            
        Returns:
            List of detected patterns
        """
        if severity:
            # Use GSI for severity filtering
            key_condition = Key('PK').eq(f'SERVICE#{service_name}') & \
                           Key('severity').eq(severity)
            
            # Additional filter for time range
            filter_expression = Attr('detected_at').between(
                start_time.isoformat(),
                end_time.isoformat()
            )
            
            response = self.patterns_table.query(
                IndexName='severity-index',
                KeyConditionExpression=key_condition,
                FilterExpression=filter_expression,
                ScanIndexForward=False
            )
        else:
            # Use main table
            key_condition = Key('PK').eq(f'SERVICE#{service_name}') & \
                           Key('SK').between(
                               f'PATTERN#{start_time.isoformat()}',
                               f'PATTERN#{end_time.isoformat()}'
                           )
            
            response = self.patterns_table.query(
                KeyConditionExpression=key_condition,
                ScanIndexForward=False
            )
        
        return [
            self._convert_decimals(item)
            for item in response.get('Items', [])
        ]
    
    # ============ HELPER METHODS ============
    
    def _convert_decimals(self, obj: Any) -> Any:
        """Convert DynamoDB Decimals to Python types.
        
        Args:
            obj: Object to convert
            
        Returns:
            Converted object
        """
        if isinstance(obj, list):
            return [self._convert_decimals(item) for item in obj]
        elif isinstance(obj, dict):
            return {key: self._convert_decimals(value) for key, value in obj.items()}
        elif isinstance(obj, Decimal):
            if obj % 1 == 0:
                return int(obj)
            else:
                return float(obj)
        else:
            return obj
    
    def _convert_floats_to_decimals(self, obj: Any) -> Any:
        """Convert Python floats to DynamoDB Decimals.
        
        Args:
            obj: Object to convert
            
        Returns:
            Converted object
        """
        if isinstance(obj, list):
            return [self._convert_floats_to_decimals(item) for item in obj]
        elif isinstance(obj, dict):
            return {key: self._convert_floats_to_decimals(value) for key, value in obj.items()}
        elif isinstance(obj, float):
            return Decimal(str(obj))
        else:
            return obj
    
    # ============ SERVICES OPERATIONS ============
    
    def register_service(self, service: Service) -> None:
        """Register a new service.
        
        Args:
            service: Service entity to register
        """
        item = service.to_dynamodb_item()
        self.services_table.put_item(Item=item)
    
    def get_service(self, service_name: str) -> Optional[Service]:
        """Get service by name.
        
        Args:
            service_name: Service identifier
            
        Returns:
            Service entity if found, None otherwise
        """
        response = self.services_table.get_item(
            Key={'service_name': service_name}
        )
        
        if 'Item' in response:
            return Service.from_dict(response['Item'])
        return None
    
    def update_service(self, service: Service) -> None:
        """Update existing service.
        
        Args:
            service: Service entity with updated data
        """
        item = service.to_dynamodb_item()
        self.services_table.put_item(Item=item)
    
    def get_all_services(self) -> List[Service]:
        """Get all registered services.
        
        Returns:
            List of all services
        """
        response = self.services_table.scan()
        return [
            Service.from_dict(item)
            for item in response.get('Items', [])
        ]
    
    def get_services_by_status(self, status: ServiceStatus) -> List[Service]:
        """Get services filtered by status.
        
        Args:
            status: Service status to filter by
            
        Returns:
            List of services with given status
        """
        response = self.services_table.query(
            IndexName='status-index',
            KeyConditionExpression=Key('status').eq(status.value)
        )
        
        return [
            Service.from_dict(item)
            for item in response.get('Items', [])
        ]
    
    def update_last_seen(self, service_name: str, log_count: int = 1) -> None:
        """Update service last_seen timestamp and increment log counter.
        
        Args:
            service_name: Service identifier
            log_count: Number of logs to add to counter
        """
        self.services_table.update_item(
            Key={'service_name': service_name},
            UpdateExpression='SET last_seen = :ls, total_logs = if_not_exists(total_logs, :zero) + :count',
            ExpressionAttributeValues={
                ':ls': datetime.utcnow().isoformat(),
                ':count': log_count,
                ':zero': 0
            }
        )
