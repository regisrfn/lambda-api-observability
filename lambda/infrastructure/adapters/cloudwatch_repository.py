"""CloudWatch Logs Repository - Infrastructure Layer."""

import boto3
import time
from datetime import datetime
from typing import List, Optional, Dict, Any

from domain.entities.log_entry import LogEntry
from config import AWS_REGION, CLOUDWATCH_LOG_GROUP


class CloudWatchRepository:
    """Repository for CloudWatch Logs operations."""
    
    def __init__(self):
        """Initialize CloudWatch Logs client."""
        self.logs_client = boto3.client('logs', region_name=AWS_REGION)
    
    def query_logs_insights(
        self,
        log_group: str,
        query: str,
        start_time: datetime,
        end_time: datetime,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Execute CloudWatch Logs Insights query.
        
        Args:
            log_group: CloudWatch log group name
            query: Logs Insights query string
            start_time: Start of time range
            end_time: End of time range
            limit: Maximum number of results
            
        Returns:
            List of query results
        """
        # Start query
        start_query_response = self.logs_client.start_query(
            logGroupName=log_group,
            startTime=int(start_time.timestamp()),
            endTime=int(end_time.timestamp()),
            queryString=query,
            limit=limit
        )
        
        query_id = start_query_response['queryId']
        
        # Poll for results
        response = None
        max_attempts = 30
        attempt = 0
        
        while attempt < max_attempts:
            response = self.logs_client.get_query_results(queryId=query_id)
            
            if response['status'] == 'Complete':
                break
            elif response['status'] == 'Failed':
                raise RuntimeError(f"CloudWatch Logs query failed: {query_id}")
            elif response['status'] == 'Cancelled':
                raise RuntimeError(f"CloudWatch Logs query cancelled: {query_id}")
            
            time.sleep(1)
            attempt += 1
        
        if response is None or response['status'] != 'Complete':
            raise TimeoutError(f"CloudWatch Logs query timeout: {query_id}")
        
        # Convert results to dict format
        results = []
        for result in response.get('results', []):
            result_dict = {}
            for field in result:
                result_dict[field['field']] = field['value']
            results.append(result_dict)
        
        return results
    
    def query_error_logs(
        self,
        log_group: str,
        service_name: str,
        start_time: datetime,
        end_time: datetime,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Query error logs from CloudWatch.
        
        Args:
            log_group: CloudWatch log group name
            service_name: Service identifier
            start_time: Start of time range
            end_time: End of time range
            limit: Maximum number of results
            
        Returns:
            List of error log entries
        """
        query = f'''
        fields @timestamp, @message, @logStream
        | filter service_name = "{service_name}"
        | filter level = "ERROR" or status = "error"
        | sort @timestamp desc
        '''
        
        return self.query_logs_insights(
            log_group=log_group,
            query=query,
            start_time=start_time,
            end_time=end_time,
            limit=limit
        )
    
    def query_latency_stats(
        self,
        log_group: str,
        service_name: str,
        start_time: datetime,
        end_time: datetime
    ) -> Dict[str, Any]:
        """Query latency statistics from CloudWatch.
        
        Args:
            log_group: CloudWatch log group name
            service_name: Service identifier
            start_time: Start of time range
            end_time: End of time range
            
        Returns:
            Latency statistics (avg, p50, p95, p99)
        """
        query = f'''
        fields duration_ms
        | filter service_name = "{service_name}"
        | filter duration_ms > 0
        | stats avg(duration_ms) as avg_duration,
                pct(duration_ms, 50) as p50,
                pct(duration_ms, 95) as p95,
                pct(duration_ms, 99) as p99,
                count(*) as request_count
        '''
        
        results = self.query_logs_insights(
            log_group=log_group,
            query=query,
            start_time=start_time,
            end_time=end_time,
            limit=1
        )
        
        if results:
            return {
                'avg_duration': float(results[0].get('avg_duration', 0)),
                'p50': float(results[0].get('p50', 0)),
                'p95': float(results[0].get('p95', 0)),
                'p99': float(results[0].get('p99', 0)),
                'request_count': int(results[0].get('request_count', 0))
            }
        
        return {
            'avg_duration': 0,
            'p50': 0,
            'p95': 0,
            'p99': 0,
            'request_count': 0
        }
    
    def query_endpoint_stats(
        self,
        log_group: str,
        service_name: str,
        start_time: datetime,
        end_time: datetime,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """Query statistics by endpoint from CloudWatch.
        
        Args:
            log_group: CloudWatch log group name
            service_name: Service identifier
            start_time: Start of time range
            end_time: End of time range
            limit: Maximum number of endpoints
            
        Returns:
            List of endpoint statistics
        """
        query = f'''
        fields endpoint
        | filter service_name = "{service_name}"
        | stats count(*) as total_requests,
                sum(status = "error") as error_count,
                avg(duration_ms) as avg_duration
                by endpoint
        | sort total_requests desc
        '''
        
        return self.query_logs_insights(
            log_group=log_group,
            query=query,
            start_time=start_time,
            end_time=end_time,
            limit=limit
        )
    
    def put_log_events(
        self,
        log_group: str,
        log_stream: str,
        log_events: List[Dict[str, Any]]
    ) -> None:
        """Put log events to CloudWatch Logs.
        
        Args:
            log_group: CloudWatch log group name
            log_stream: CloudWatch log stream name
            log_events: List of log events to put
        """
        try:
            # Try to create log stream (idempotent)
            self.logs_client.create_log_stream(
                logGroupName=log_group,
                logStreamName=log_stream
            )
        except self.logs_client.exceptions.ResourceAlreadyExistsException:
            pass  # Stream already exists
        
        # Put log events
        self.logs_client.put_log_events(
            logGroupName=log_group,
            logStreamName=log_stream,
            logEvents=log_events
        )
