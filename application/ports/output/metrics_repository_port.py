"""Metrics Repository Port - Interface for metrics storage operations."""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional

from domain.entities import MetricDataPoint


class IMetricsRepository(ABC):
    """Interface for metrics repository operations."""
    
    @abstractmethod
    def put_metric(
        self,
        service_name: str,
        metric_type: str,
        timestamp: datetime,
        value: float,
        metadata: Optional[dict] = None
    ) -> None:
        """Store metric data point.
        
        Args:
            service_name: Service identifier
            metric_type: Type of metric (e.g., 'error_rate', 'latency_p95')
            timestamp: Metric timestamp
            value: Metric value
            metadata: Optional metadata
        """
        pass
    
    @abstractmethod
    def query_metrics(
        self,
        service_name: str,
        metric_type: str,
        start_time: datetime,
        end_time: datetime,
        period: Optional[str] = None
    ) -> List[MetricDataPoint]:
        """Query metrics within time range.
        
        Args:
            service_name: Service identifier
            metric_type: Type of metric
            start_time: Start of time range
            end_time: End of time range
            period: Optional aggregation period
            
        Returns:
            List of metric data points
        """
        pass
