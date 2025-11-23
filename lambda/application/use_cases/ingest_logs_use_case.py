"""Ingest Logs Use Case - Application Layer."""

from typing import List
from dataclasses import dataclass

from domain.entities.log_entry import LogEntry
from application.ports.output import ILogRepository


@dataclass
class IngestLogsRequest:
    """Request model for log ingestion."""
    
    log_entries: List[LogEntry]


@dataclass
class IngestLogsResponse:
    """Response model for log ingestion."""
    
    ingested_count: int
    failed_count: int = 0


class IngestLogsUseCase:
    """Use case for ingesting logs into storage."""
    
    def __init__(self, log_repository: ILogRepository):
        """Initialize use case with repository dependency.
        
        Args:
            log_repository: Repository for log operations
        """
        self.log_repository = log_repository
    
    def execute(self, request: IngestLogsRequest) -> IngestLogsResponse:
        """Execute log ingestion use case.
        
        Args:
            request: Ingestion parameters with log entries
            
        Returns:
            IngestLogsResponse with ingestion results
            
        Raises:
            ValueError: If log entries are empty or invalid
        """
        if not request.log_entries:
            raise ValueError("log_entries cannot be empty")
        
        # Validate log entries
        valid_logs = []
        failed_count = 0
        
        for log_entry in request.log_entries:
            try:
                # Basic validation
                if not log_entry.service_name or not log_entry.timestamp:
                    failed_count += 1
                    continue
                
                valid_logs.append(log_entry)
                
            except Exception:
                failed_count += 1
        
        # Batch insert valid logs
        if valid_logs:
            self.log_repository.batch_put_logs(valid_logs)
        
        return IngestLogsResponse(
            ingested_count=len(valid_logs),
            failed_count=failed_count
        )
