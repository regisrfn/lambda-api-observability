"""
Domain Entity: LogEntry
Representa um log padronizado do sistema de observabilidade
"""
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum
from decimal import Decimal


class LogLevel(str, Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARN = "WARN"
    ERROR = "ERROR"


class LogStatus(str, Enum):
    SUCCESS = "success"
    ERROR = "error"


@dataclass
class LogEntry:
    """
    Entidade de domínio para logs estruturados
    
    Schema padronizado para todos os services.
    Flexível para suportar APIs, workers, cron jobs, etc.
    """
    timestamp: str  # ISO 8601
    service_name: str
    trace_id: str
    level: LogLevel
    status: LogStatus
    message: str = ""  # Log message content
    duration_ms: float = 0.0
    endpoint: str = "unknown"
    span_name: Optional[str] = None
    span_event: Optional[str] = None  # start or end
    error_type: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Converter para dicionário"""
        return {
            'timestamp': self.timestamp,
            'service_name': self.service_name,
            'trace_id': self.trace_id,
            'level': self.level.value if isinstance(self.level, LogLevel) else self.level,
            'message': self.message,
            'duration_ms': self.duration_ms,
            'status': self.status.value if isinstance(self.status, LogStatus) else self.status,
            'endpoint': self.endpoint,
            'span_name': self.span_name,
            'span_event': self.span_event,
            'error_type': self.error_type,
            'metadata': self.metadata or {}
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'LogEntry':
        """Criar a partir de dicionário"""
        return cls(
            timestamp=data['timestamp'],
            service_name=data['service_name'],
            trace_id=data['trace_id'],
            level=LogLevel(data['level']),
            message=data.get('message', ''),
            duration_ms=float(data.get('duration_ms', 0.0)),
            status=LogStatus(data['status']),
            endpoint=data.get('endpoint', 'unknown'),
            span_name=data.get('span_name'),
            span_event=data.get('span_event'),
            error_type=data.get('error_type'),
            metadata=data.get('metadata', {})
        )
    
    def to_dynamodb_item(self) -> Dict[str, Any]:
        """
        Converter para item DynamoDB
        PK: SERVICE#{service_name}
        SK: LOG#{timestamp}
        
        Note: Converts float to Decimal for DynamoDB compatibility
        """
        item = self.to_dict()
        
        # Convert float to Decimal (DynamoDB requirement)
        if isinstance(item['duration_ms'], float):
            item['duration_ms'] = Decimal(str(item['duration_ms']))
        
        # Convert span_duration_ms in metadata if present
        if item.get('metadata') and 'span_duration_ms' in item['metadata']:
            if isinstance(item['metadata']['span_duration_ms'], (float, int)):
                item['metadata']['span_duration_ms'] = Decimal(str(item['metadata']['span_duration_ms']))
        
        return {
            'PK': f'SERVICE#{self.service_name}',
            'SK': f'LOG#{self.timestamp}',
            **item
        }
    
    def validate(self) -> bool:
        """Validar campos obrigatórios mínimos"""
        if not self.timestamp or not self.service_name or not self.trace_id:
            return False
        return True
