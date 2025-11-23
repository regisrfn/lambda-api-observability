"""Application Ports - Interfaces for dependency inversion."""

from .output.log_repository_port import ILogRepository
from .output.metrics_repository_port import IMetricsRepository
from .output.patterns_repository_port import IPatternsRepository

__all__ = [
    "ILogRepository",
    "IMetricsRepository",
    "IPatternsRepository",
]
