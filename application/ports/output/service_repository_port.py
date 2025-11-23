"""Service Repository Port - Output Port for Service operations."""

from abc import ABC, abstractmethod
from typing import List, Optional

from domain.entities import Service, ServiceStatus


class IServiceRepository(ABC):
    """
    Interface for Service repository operations.
    
    Defines contract for managing monitored services in persistence layer.
    """
    
    @abstractmethod
    def register_service(self, service: Service) -> None:
        """
        Register a new service in the system.
        
        Args:
            service: Service entity to register
        """
        pass
    
    @abstractmethod
    def get_service(self, service_name: str) -> Optional[Service]:
        """
        Get service by name.
        
        Args:
            service_name: Service identifier
            
        Returns:
            Service entity if found, None otherwise
        """
        pass
    
    @abstractmethod
    def update_service(self, service: Service) -> None:
        """
        Update existing service information.
        
        Args:
            service: Service entity with updated data
        """
        pass
    
    @abstractmethod
    def get_all_services(self) -> List[Service]:
        """
        Get all registered services.
        
        Returns:
            List of all services
        """
        pass
    
    @abstractmethod
    def get_services_by_status(self, status: ServiceStatus) -> List[Service]:
        """
        Get services filtered by status.
        
        Args:
            status: Service status to filter by
            
        Returns:
            List of services with given status
        """
        pass
    
    @abstractmethod
    def update_last_seen(self, service_name: str, log_count: int = 1) -> None:
        """
        Update service last_seen timestamp and increment log counter.
        
        Args:
            service_name: Service identifier
            log_count: Number of logs to add to counter (default: 1)
        """
        pass
