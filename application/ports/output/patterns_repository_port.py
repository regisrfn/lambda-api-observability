"""Patterns Repository Port - Interface for pattern detection storage."""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional

from domain.entities import DetectedPattern


class IPatternsRepository(ABC):
    """Interface for patterns repository operations."""
    
    @abstractmethod
    def put_pattern(self, pattern: DetectedPattern) -> None:
        """Store detected pattern.
        
        Args:
            pattern: Detected pattern to store
        """
        pass
    
    @abstractmethod
    def query_patterns(
        self,
        service_name: str,
        start_time: datetime,
        end_time: datetime,
        severity: Optional[str] = None
    ) -> List[dict]:
        """Query detected patterns.
        
        Args:
            service_name: Service identifier
            start_time: Start of time range
            end_time: End of time range
            severity: Optional severity filter
            
        Returns:
            List of pattern dictionaries
        """
        pass
