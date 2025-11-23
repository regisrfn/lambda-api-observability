"""Output Ports - Interfaces for external dependencies."""

from .log_repository_port import ILogRepository
from .metrics_repository_port import IMetricsRepository
from .patterns_repository_port import IPatternsRepository
from .service_repository_port import IServiceRepository

__all__ = [
    "ILogRepository",
    "IMetricsRepository",
    "IPatternsRepository",
    "IServiceRepository",
]
