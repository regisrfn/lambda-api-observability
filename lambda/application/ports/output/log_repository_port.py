"""Log Repository Port - Interface for log storage operations."""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional

from domain.entities.log_entry import LogEntry, LogLevel, LogStatus


class ILogRepository(ABC):
    """Interface for log repository operations."""
    
    @abstractmethod
    def put_log(self, log_entry: LogEntry) -> None:
        """Store log entry.
        
        Args:
            log_entry: Log entry to store
        """
        pass
    
    @abstractmethod
    def get_log(self, service_name: str, timestamp: str) -> Optional[LogEntry]:
        """Get specific log entry.
        
        Args:
            service_name: Service identifier
            timestamp: ISO format timestamp
            
        Returns:
            LogEntry if found, None otherwise
        """
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
    def batch_put_logs(self, log_entries: List[LogEntry]) -> None:
        """Store multiple log entries in batch.
        
        Args:
            log_entries: List of log entries to store
        """
        pass
