"""Metric Data Point Entity - Domain Layer."""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class MetricDataPoint:
    """Single metric data point.
    
    Represents a time-series data point with timestamp, value, and count.
    Used by metrics aggregation to return time-series data.
    """
    
    timestamp: datetime
    value: float
    count: int
