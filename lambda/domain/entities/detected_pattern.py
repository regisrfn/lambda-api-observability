"""Detected Pattern Entity - Domain Layer."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from enum import Enum


class PatternType(str, Enum):
    """Types of detectable patterns."""
    
    ERROR_SPIKE = "error_spike"
    LATENCY_INCREASE = "latency_increase"
    TRAFFIC_ANOMALY = "traffic_anomaly"
    ENDPOINT_DEGRADATION = "endpoint_degradation"


class Severity(str, Enum):
    """Pattern severity levels."""
    
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class DetectedPattern:
    """Detected pattern information.
    
    Represents an anomaly or pattern detected in the observability data.
    Used by pattern detection to report issues.
    """
    
    pattern_type: PatternType
    severity: Severity
    service_name: str
    detected_at: datetime
    description: str
    affected_endpoint: Optional[str] = None
    baseline_value: Optional[float] = None
    current_value: Optional[float] = None
    threshold: Optional[float] = None
