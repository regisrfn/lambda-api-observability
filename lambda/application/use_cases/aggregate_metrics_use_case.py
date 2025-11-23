"""Aggregate Metrics Use Case - Application Layer."""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum

from application.ports.output import ILogRepository, IMetricsRepository
from domain.entities import MetricDataPoint


class MetricType(str, Enum):
    """Supported metric types."""
    
    COUNT = "count"
    AVG_DURATION = "avg_duration"
    ERROR_RATE = "error_rate"
    P95_DURATION = "p95_duration"
    P99_DURATION = "p99_duration"


class AggregationPeriod(str, Enum):
    """Aggregation time periods."""
    
    MINUTE = "1m"
    FIVE_MINUTES = "5m"
    FIFTEEN_MINUTES = "15m"
    HOUR = "1h"
    DAY = "1d"


@dataclass
class AggregateMetricsRequest:
    """Request model for metrics aggregation."""
    
    service_name: str
    start_time: datetime
    end_time: datetime
    metric_type: MetricType
    period: AggregationPeriod = AggregationPeriod.FIVE_MINUTES
    endpoint: Optional[str] = None


@dataclass
class AggregateMetricsResponse:
    """Response model for aggregated metrics."""
    
    service_name: str
    metric_type: MetricType
    period: AggregationPeriod
    data_points: List[MetricDataPoint]
    total_count: int


class AggregateMetricsUseCase:
    """Use case for aggregating metrics from logs."""
    
    def __init__(
        self, 
        metrics_repository: IMetricsRepository, 
        log_repository: ILogRepository
    ):
        """Initialize use case with repositories.
        
        Args:
            metrics_repository: Repository for pre-aggregated metrics
            log_repository: Repository for raw logs (fallback)
        """
        self.metrics_repository = metrics_repository
        self.log_repository = log_repository
    
    def execute(self, request: AggregateMetricsRequest) -> AggregateMetricsResponse:
        """Execute metrics aggregation use case.
        
        Args:
            request: Aggregation parameters
            
        Returns:
            AggregateMetricsResponse with time-series data
            
        Raises:
            ValueError: If parameters are invalid
        """
        # Validate request
        if not request.service_name:
            raise ValueError("service_name is required")
        
        if request.start_time >= request.end_time:
            raise ValueError("start_time must be before end_time")
        
        # Try to get pre-aggregated metrics first
        metrics = self.metrics_repository.query_metrics(
            service_name=request.service_name,
            metric_type=request.metric_type.value,
            start_time=request.start_time,
            end_time=request.end_time,
            period=request.period.value
        )
        
        # If no pre-aggregated metrics, compute from logs
        if not metrics:
            metrics = self._compute_metrics_from_logs(request)
        
        # Convert to data points
        data_points = [
            MetricDataPoint(
                timestamp=datetime.fromisoformat(m["timestamp"]),
                value=self._extract_metric_value(m, request.metric_type),
                count=m.get("count", 0)
            )
            for m in metrics
        ]
        
        return AggregateMetricsResponse(
            service_name=request.service_name,
            metric_type=request.metric_type,
            period=request.period,
            data_points=data_points,
            total_count=sum(dp.count for dp in data_points)
        )
    
    def _compute_metrics_from_logs(
        self, 
        request: AggregateMetricsRequest
    ) -> List[Dict[str, Any]]:
        """Compute metrics from raw logs when pre-aggregated not available.
        
        Args:
            request: Aggregation parameters
            
        Returns:
            List of computed metrics
        """
        # Query logs
        logs = self.log_repository.query_logs(
            service_name=request.service_name,
            start_time=request.start_time,
            end_time=request.end_time,
            endpoint=request.endpoint,
            limit=10000  # High limit for aggregation
        )
        
        # Group by period
        period_buckets: Dict[str, List] = {}
        period_seconds = self._period_to_seconds(request.period)
        
        for log in logs:
            bucket_time = self._round_to_period(
                datetime.fromisoformat(log.timestamp),
                period_seconds
            )
            bucket_key = bucket_time.isoformat()
            
            if bucket_key not in period_buckets:
                period_buckets[bucket_key] = []
            period_buckets[bucket_key].append(log)
        
        # Compute aggregated metrics
        metrics = []
        for timestamp, bucket_logs in sorted(period_buckets.items()):
            metric = {
                "timestamp": timestamp,
                "period": request.period.value,
                "count": len(bucket_logs),
                "total_duration": sum(
                    log.duration_ms for log in bucket_logs 
                    if log.duration_ms
                ),
                "error_count": sum(
                    1 for log in bucket_logs 
                    if log.status == "error"
                ),
            }
            
            # Compute percentiles if needed
            if request.metric_type in [MetricType.P95_DURATION, MetricType.P99_DURATION]:
                durations = sorted([
                    log.duration_ms for log in bucket_logs 
                    if log.duration_ms
                ])
                if durations:
                    if request.metric_type == MetricType.P95_DURATION:
                        idx = int(len(durations) * 0.95)
                        metric["p95_duration"] = durations[idx]
                    else:
                        idx = int(len(durations) * 0.99)
                        metric["p99_duration"] = durations[idx]
            
            metrics.append(metric)
        
        return metrics
    
    def _extract_metric_value(
        self, 
        metric: Dict[str, Any], 
        metric_type: MetricType
    ) -> float:
        """Extract specific metric value from aggregated data.
        
        Args:
            metric: Aggregated metric data
            metric_type: Type of metric to extract
            
        Returns:
            Metric value
        """
        if metric_type == MetricType.COUNT:
            return float(metric.get("count", 0))
        
        elif metric_type == MetricType.AVG_DURATION:
            total = metric.get("total_duration", 0)
            count = metric.get("count", 0)
            return total / count if count > 0 else 0.0
        
        elif metric_type == MetricType.ERROR_RATE:
            errors = metric.get("error_count", 0)
            count = metric.get("count", 0)
            return (errors / count * 100) if count > 0 else 0.0
        
        elif metric_type == MetricType.P95_DURATION:
            return float(metric.get("p95_duration", 0))
        
        elif metric_type == MetricType.P99_DURATION:
            return float(metric.get("p99_duration", 0))
        
        return 0.0
    
    def _period_to_seconds(self, period: AggregationPeriod) -> int:
        """Convert period enum to seconds.
        
        Args:
            period: Aggregation period
            
        Returns:
            Number of seconds in period
        """
        mapping = {
            AggregationPeriod.MINUTE: 60,
            AggregationPeriod.FIVE_MINUTES: 300,
            AggregationPeriod.FIFTEEN_MINUTES: 900,
            AggregationPeriod.HOUR: 3600,
            AggregationPeriod.DAY: 86400,
        }
        return mapping[period]
    
    def _round_to_period(self, dt: datetime, period_seconds: int) -> datetime:
        """Round datetime to period boundary.
        
        Args:
            dt: Datetime to round
            period_seconds: Period size in seconds
            
        Returns:
            Rounded datetime
        """
        timestamp = int(dt.timestamp())
        rounded_timestamp = (timestamp // period_seconds) * period_seconds
        return datetime.fromtimestamp(rounded_timestamp)
