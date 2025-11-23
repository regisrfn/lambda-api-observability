"""Query Logs Use Case - Application Layer."""

from datetime import datetime
from typing import List, Optional
from dataclasses import dataclass

from domain.entities.log_entry import LogEntry, LogLevel, LogStatus
from application.ports.output import ILogRepository


@dataclass
class QueryLogsRequest:
    """Request model for querying logs."""
    
    service_name: str
    start_time: datetime
    end_time: datetime
    level: Optional[LogLevel] = None
    status: Optional[LogStatus] = None
    endpoint: Optional[str] = None
    limit: int = 100


@dataclass
class QueryLogsResponse:
    """Response model for query logs."""
    
    logs: List[LogEntry]
    count: int
    next_token: Optional[str] = None


class QueryLogsUseCase:
    """Use case for querying logs with filters."""
    
    def __init__(self, log_repository: ILogRepository):
        """Initialize use case with repository dependency.
        
        Args:
            log_repository: Repository for log operations
        """
        self.log_repository = log_repository
    
    def execute(self, request: QueryLogsRequest) -> QueryLogsResponse:
        """Execute query logs use case.
        
        Args:
            request: Query parameters
            
        Returns:
            QueryLogsResponse with filtered logs
            
        Raises:
            ValueError: If date range is invalid or service_name missing
        """
        # Validate request
        if not request.service_name:
            raise ValueError("service_name is required")
        
        if request.start_time >= request.end_time:
            raise ValueError("start_time must be before end_time")
        
        if request.limit <= 0 or request.limit > 1000:
            raise ValueError("limit must be between 1 and 1000")
        
        # Query repository
        logs = self.log_repository.query_logs(
            service_name=request.service_name,
            start_time=request.start_time,
            end_time=request.end_time,
            level=request.level,
            status=request.status,
            endpoint=request.endpoint,
            limit=request.limit
        )
        
        return QueryLogsResponse(
            logs=logs,
            count=len(logs),
            next_token=None
        )
