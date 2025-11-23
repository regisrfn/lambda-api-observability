"""Service Entity - Domain Layer."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any, Optional
from enum import Enum


class ServiceStatus(str, Enum):
    """Status of a monitored service."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    PENDING = "pending"


@dataclass
class Service:
    """
    Service entity representing a monitored application/service.
    
    Attributes:
        service_name: Unique identifier for the service
        log_group_name: CloudWatch log group name
        status: Current status (active, inactive, pending)
        first_seen: When service was first registered
        last_seen: Last time logs were received
        total_logs: Total number of logs ingested
        metadata: Additional service information
    """
    service_name: str
    log_group_name: str
    status: ServiceStatus = ServiceStatus.ACTIVE
    first_seen: Optional[str] = None
    last_seen: Optional[str] = None
    total_logs: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            'service_name': self.service_name,
            'log_group_name': self.log_group_name,
            'status': self.status.value if isinstance(self.status, ServiceStatus) else self.status,
            'first_seen': self.first_seen,
            'last_seen': self.last_seen,
            'total_logs': self.total_logs,
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Service':
        """Create Service from dictionary."""
        return cls(
            service_name=data['service_name'],
            log_group_name=data['log_group_name'],
            status=ServiceStatus(data.get('status', ServiceStatus.ACTIVE.value)),
            first_seen=data.get('first_seen'),
            last_seen=data.get('last_seen'),
            total_logs=data.get('total_logs', 0),
            metadata=data.get('metadata', {})
        )
    
    def to_dynamodb_item(self) -> Dict[str, Any]:
        """
        Convert to DynamoDB item format.
        
        Schema:
        - service_name (PK): Unique service identifier
        - log_group_name: CloudWatch log group
        - status: active | inactive | pending
        - first_seen: ISO timestamp
        - last_seen: ISO timestamp
        - total_logs: Counter
        - metadata: Additional info
        """
        return self.to_dict()
    
    def is_active(self) -> bool:
        """Check if service is actively monitored."""
        return self.status == ServiceStatus.ACTIVE
    
    def update_last_seen(self) -> None:
        """Update last_seen timestamp to now."""
        self.last_seen = datetime.utcnow().isoformat()
    
    def increment_log_count(self, count: int = 1) -> None:
        """Increment total logs counter."""
        self.total_logs += count
