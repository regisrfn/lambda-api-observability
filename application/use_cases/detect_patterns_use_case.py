"""Detect Patterns Use Case - Application Layer."""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass

from application.ports.output import ILogRepository, IMetricsRepository, IPatternsRepository
from domain.entities import DetectedPattern, PatternType, Severity


@dataclass
class DetectPatternsRequest:
    """Request model for pattern detection."""
    
    service_name: str
    lookback_minutes: int = 30
    pattern_types: Optional[List[PatternType]] = None


@dataclass
class DetectPatternsResponse:
    """Response model for detected patterns."""
    
    patterns: List[DetectedPattern]
    analyzed_period_minutes: int


class DetectPatternsUseCase:
    """Use case for detecting anomaly patterns in logs."""
    
    def __init__(
        self, 
        patterns_repository: IPatternsRepository,
        log_repository: ILogRepository,
        metrics_repository: IMetricsRepository
    ):
        """Initialize use case with repositories.
        
        Args:
            patterns_repository: Repository for storing detected patterns
            log_repository: Repository for querying logs
            metrics_repository: Repository for historical metrics
        """
        self.patterns_repository = patterns_repository
        self.log_repository = log_repository
        self.metrics_repository = metrics_repository
    
    def execute(self, request: DetectPatternsRequest) -> DetectPatternsResponse:
        """Execute pattern detection use case.
        
        Args:
            request: Detection parameters
            
        Returns:
            DetectPatternsResponse with detected patterns
            
        Raises:
            ValueError: If parameters are invalid
        """
        # Validate request
        if not request.service_name:
            raise ValueError("service_name is required")
        
        if request.lookback_minutes <= 0 or request.lookback_minutes > 1440:
            raise ValueError("lookback_minutes must be between 1 and 1440 (24h)")
        
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(minutes=request.lookback_minutes)
        
        # Determine which patterns to detect
        pattern_types = request.pattern_types or list(PatternType)
        
        # Detect patterns
        detected_patterns = []
        
        if PatternType.ERROR_SPIKE in pattern_types:
            patterns = self._detect_error_spike(
                request.service_name, 
                start_time, 
                end_time
            )
            detected_patterns.extend(patterns)
        
        if PatternType.LATENCY_INCREASE in pattern_types:
            patterns = self._detect_latency_increase(
                request.service_name, 
                start_time, 
                end_time
            )
            detected_patterns.extend(patterns)
        
        if PatternType.TRAFFIC_ANOMALY in pattern_types:
            patterns = self._detect_traffic_anomaly(
                request.service_name, 
                start_time, 
                end_time
            )
            detected_patterns.extend(patterns)
        
        if PatternType.ENDPOINT_DEGRADATION in pattern_types:
            patterns = self._detect_endpoint_degradation(
                request.service_name, 
                start_time, 
                end_time
            )
            detected_patterns.extend(patterns)
        
        # Store detected patterns
        for pattern in detected_patterns:
            self.patterns_repository.put_pattern(pattern)
        
        return DetectPatternsResponse(
            patterns=detected_patterns,
            analyzed_period_minutes=request.lookback_minutes
        )
    
    def _detect_error_spike(
        self, 
        service_name: str, 
        start_time: datetime, 
        end_time: datetime
    ) -> List[DetectedPattern]:
        """Detect sudden increase in error rate.
        
        Args:
            service_name: Service to analyze
            start_time: Analysis start time
            end_time: Analysis end time
            
        Returns:
            List of detected error spike patterns
        """
        patterns = []
        
        # Get recent logs
        recent_logs = self.log_repository.query_logs(
            service_name=service_name,
            start_time=start_time,
            end_time=end_time,
            limit=1000
        )
        
        if len(recent_logs) < 10:  # Not enough data
            return patterns
        
        # Calculate current error rate
        error_count = sum(1 for log in recent_logs if log.status == "error")
        current_error_rate = (error_count / len(recent_logs)) * 100
        
        # Get baseline from historical metrics
        baseline_start = start_time - timedelta(hours=24)
        historical_metrics = self.metrics_repository.query_metrics(
            service_name=service_name,
            start_time=baseline_start,
            end_time=start_time,
            period="1h"
        )
        
        if historical_metrics:
            baseline_error_rate = sum(
                m.get("error_count", 0) / m.get("count", 1) * 100
                for m in historical_metrics
            ) / len(historical_metrics)
            
            # Detect spike: 3x baseline or >20% absolute
            if current_error_rate > baseline_error_rate * 3 or current_error_rate > 20:
                severity = self._calculate_severity(
                    current_error_rate, 
                    baseline_error_rate,
                    multiplier=3
                )
                
                patterns.append(DetectedPattern(
                    pattern_type=PatternType.ERROR_SPIKE,
                    severity=severity,
                    service_name=service_name,
                    detected_at=datetime.utcnow(),
                    description=f"Error rate spiked to {current_error_rate:.1f}% from baseline {baseline_error_rate:.1f}%",
                    baseline_value=baseline_error_rate,
                    current_value=current_error_rate,
                    threshold=baseline_error_rate * 3
                ))
        
        return patterns
    
    def _detect_latency_increase(
        self, 
        service_name: str, 
        start_time: datetime, 
        end_time: datetime
    ) -> List[DetectedPattern]:
        """Detect significant increase in response latency.
        
        Args:
            service_name: Service to analyze
            start_time: Analysis start time
            end_time: Analysis end time
            
        Returns:
            List of detected latency patterns
        """
        patterns = []
        
        # Get recent logs with duration
        recent_logs = self.log_repository.query_logs(
            service_name=service_name,
            start_time=start_time,
            end_time=end_time,
            limit=1000
        )
        
        logs_with_duration = [log for log in recent_logs if log.duration_ms]
        
        if len(logs_with_duration) < 10:
            return patterns
        
        # Calculate current p95 latency
        durations = sorted([log.duration_ms for log in logs_with_duration])
        p95_idx = int(len(durations) * 0.95)
        current_p95 = durations[p95_idx]
        
        # Get baseline
        baseline_start = start_time - timedelta(hours=24)
        historical_metrics = self.metrics_repository.query_metrics(
            service_name=service_name,
            start_time=baseline_start,
            end_time=start_time,
            period="1h"
        )
        
        if historical_metrics:
            baseline_p95 = sum(
                m.get("p95_duration", 0) for m in historical_metrics
            ) / len(historical_metrics)
            
            # Detect latency increase: 2x baseline or >500ms increase
            if current_p95 > baseline_p95 * 2 or current_p95 - baseline_p95 > 500:
                severity = self._calculate_severity(
                    current_p95, 
                    baseline_p95,
                    multiplier=2
                )
                
                patterns.append(DetectedPattern(
                    pattern_type=PatternType.LATENCY_INCREASE,
                    severity=severity,
                    service_name=service_name,
                    detected_at=datetime.utcnow(),
                    description=f"P95 latency increased to {current_p95:.0f}ms from baseline {baseline_p95:.0f}ms",
                    baseline_value=baseline_p95,
                    current_value=current_p95,
                    threshold=baseline_p95 * 2
                ))
        
        return patterns
    
    def _detect_traffic_anomaly(
        self, 
        service_name: str, 
        start_time: datetime, 
        end_time: datetime
    ) -> List[DetectedPattern]:
        """Detect unusual traffic patterns (spike or drop).
        
        Args:
            service_name: Service to analyze
            start_time: Analysis start time
            end_time: Analysis end time
            
        Returns:
            List of detected traffic anomalies
        """
        patterns = []
        
        # Get recent log count
        recent_logs = self.log_repository.query_logs(
            service_name=service_name,
            start_time=start_time,
            end_time=end_time,
            limit=10000
        )
        
        current_count = len(recent_logs)
        period_minutes = (end_time - start_time).total_seconds() / 60
        current_rate = current_count / period_minutes
        
        # Get baseline rate
        baseline_start = start_time - timedelta(hours=24)
        baseline_logs = self.log_repository.query_logs(
            service_name=service_name,
            start_time=baseline_start,
            end_time=start_time,
            limit=10000
        )
        
        baseline_count = len(baseline_logs)
        baseline_period_minutes = (start_time - baseline_start).total_seconds() / 60
        baseline_rate = baseline_count / baseline_period_minutes
        
        if baseline_rate > 0:
            # Detect spike (5x) or drop (0.2x)
            if current_rate > baseline_rate * 5:
                patterns.append(DetectedPattern(
                    pattern_type=PatternType.TRAFFIC_ANOMALY,
                    severity=Severity.MEDIUM,
                    service_name=service_name,
                    detected_at=datetime.utcnow(),
                    description=f"Traffic spike: {current_rate:.1f} req/min vs baseline {baseline_rate:.1f} req/min",
                    baseline_value=baseline_rate,
                    current_value=current_rate,
                    threshold=baseline_rate * 5
                ))
            elif current_rate < baseline_rate * 0.2 and baseline_rate > 1:
                patterns.append(DetectedPattern(
                    pattern_type=PatternType.TRAFFIC_ANOMALY,
                    severity=Severity.HIGH,
                    service_name=service_name,
                    detected_at=datetime.utcnow(),
                    description=f"Traffic drop: {current_rate:.1f} req/min vs baseline {baseline_rate:.1f} req/min",
                    baseline_value=baseline_rate,
                    current_value=current_rate,
                    threshold=baseline_rate * 0.2
                ))
        
        return patterns
    
    def _detect_endpoint_degradation(
        self, 
        service_name: str, 
        start_time: datetime, 
        end_time: datetime
    ) -> List[DetectedPattern]:
        """Detect specific endpoints with degraded performance.
        
        Args:
            service_name: Service to analyze
            start_time: Analysis start time
            end_time: Analysis end time
            
        Returns:
            List of detected endpoint degradation patterns
        """
        patterns = []
        
        # Get recent logs grouped by endpoint
        recent_logs = self.log_repository.query_logs(
            service_name=service_name,
            start_time=start_time,
            end_time=end_time,
            limit=1000
        )
        
        # Group by endpoint
        endpoint_logs: Dict[str, List] = {}
        for log in recent_logs:
            if log.endpoint:
                if log.endpoint not in endpoint_logs:
                    endpoint_logs[log.endpoint] = []
                endpoint_logs[log.endpoint].append(log)
        
        # Analyze each endpoint
        for endpoint, logs in endpoint_logs.items():
            if len(logs) < 5:
                continue
            
            error_count = sum(1 for log in logs if log.status == "error")
            error_rate = (error_count / len(logs)) * 100
            
            # Endpoint with >30% error rate
            if error_rate > 30:
                patterns.append(DetectedPattern(
                    pattern_type=PatternType.ENDPOINT_DEGRADATION,
                    severity=Severity.HIGH if error_rate > 50 else Severity.MEDIUM,
                    service_name=service_name,
                    detected_at=datetime.utcnow(),
                    description=f"Endpoint {endpoint} has {error_rate:.1f}% error rate",
                    affected_endpoint=endpoint,
                    current_value=error_rate,
                    threshold=30.0
                ))
        
        return patterns
    
    def _calculate_severity(
        self, 
        current: float, 
        baseline: float, 
        multiplier: float
    ) -> Severity:
        """Calculate severity based on deviation from baseline.
        
        Args:
            current: Current metric value
            baseline: Baseline value
            multiplier: Threshold multiplier
            
        Returns:
            Severity level
        """
        if baseline == 0:
            return Severity.MEDIUM
        
        ratio = current / baseline
        
        if ratio > multiplier * 2:
            return Severity.CRITICAL
        elif ratio > multiplier * 1.5:
            return Severity.HIGH
        elif ratio > multiplier:
            return Severity.MEDIUM
        else:
            return Severity.LOW
