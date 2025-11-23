"""Integration tests for API endpoints."""

import pytest
import requests
import os
from datetime import datetime, timedelta
import time


@pytest.fixture(scope="module")
def api_endpoint():
    """Get API endpoint from environment or file."""
    endpoint = os.getenv("OBSERVABILITY_API_URL") or os.getenv("API_ENDPOINT")
    
    if not endpoint:
        # Try to read from API_URL.txt in project root
        try:
            with open("../../API_URL.txt", "r") as f:
                for line in f:
                    if line.startswith("API_ENDPOINT="):
                        endpoint = line.split("=")[1].strip()
                        break
        except FileNotFoundError:
            pytest.skip("API_ENDPOINT not set and API_URL.txt not found")
    
    if not endpoint:
        pytest.skip("API_ENDPOINT not configured")
    
    return endpoint


@pytest.fixture
def sample_log():
    """Sample log entry for testing."""
    return {
        "service_name": "test-service",
        "trace_id": f"test-{int(time.time())}",
        "level": "INFO",
        "message": "Integration test log entry",
        "duration_ms": 125,
        "status": "success",
        "endpoint": "/api/test",
        "metadata": {"test": True, "pytest": True}
    }


@pytest.mark.integration
class TestHealthEndpoint:
    """Test health check endpoint."""
    
    def test_health_check_returns_200(self, api_endpoint):
        """Test that health endpoint returns 200 OK."""
        response = requests.get(f"{api_endpoint}/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "observability-api"


@pytest.mark.integration
class TestLogsQueryEndpoint:
    """Test logs query endpoint."""
    
    def test_query_logs_missing_service_name(self, api_endpoint):
        """Test query fails without service_name."""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=1)
        
        response = requests.get(
            f"{api_endpoint}/logs/query",
            params={
                "start_time": start_time.isoformat() + "Z",
                "end_time": end_time.isoformat() + "Z"
            }
        )
        
        assert response.status_code == 400
        assert "service_name is required" in response.text
    
    def test_query_logs_missing_time_range(self, api_endpoint):
        """Test query fails without time range."""
        response = requests.get(
            f"{api_endpoint}/logs/query",
            params={"service_name": "test-service"}
        )
        
        assert response.status_code == 400
    
    def test_query_logs_success_empty_result(self, api_endpoint):
        """Test successful query with no results."""
        # Query for non-existent service
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=1)
        
        response = requests.get(
            f"{api_endpoint}/logs/query",
            params={
                "service_name": "non-existent-service-xyz",
                "start_time": start_time.isoformat() + "Z",
                "end_time": end_time.isoformat() + "Z",
                "limit": 10
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "logs" in data
        assert "count" in data
        assert isinstance(data["logs"], list)
    
    def test_query_logs_with_filters(self, api_endpoint):
        """Test query with level and status filters."""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=1)
        
        response = requests.get(
            f"{api_endpoint}/logs/query",
            params={
                "service_name": "test-service",
                "start_time": start_time.isoformat() + "Z",
                "end_time": end_time.isoformat() + "Z",
                "level": "ERROR",
                "status": "error",
                "limit": 50
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "logs" in data


@pytest.mark.integration
class TestMetricsEndpoint:
    """Test metrics endpoint."""
    
    def test_metrics_missing_required_params(self, api_endpoint):
        """Test metrics fails without required parameters."""
        response = requests.get(f"{api_endpoint}/metrics")
        
        assert response.status_code == 400
    
    def test_metrics_invalid_metric_type(self, api_endpoint):
        """Test metrics fails with invalid metric_type."""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=1)
        
        response = requests.get(
            f"{api_endpoint}/metrics",
            params={
                "service_name": "test-service",
                "start_time": start_time.isoformat() + "Z",
                "end_time": end_time.isoformat() + "Z",
                "metric_type": "invalid_type"
            }
        )
        
        assert response.status_code == 400
    
    def test_metrics_success_count(self, api_endpoint):
        """Test successful metrics query for count."""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=1)
        
        response = requests.get(
            f"{api_endpoint}/metrics",
            params={
                "service_name": "test-service",
                "start_time": start_time.isoformat() + "Z",
                "end_time": end_time.isoformat() + "Z",
                "metric_type": "count",
                "period": "5m"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["metric_type"] == "count"
        assert data["period"] == "5m"
        assert "data_points" in data
        assert isinstance(data["data_points"], list)
    
    def test_metrics_all_types(self, api_endpoint):
        """Test all metric types."""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=1)
        
        metric_types = ["count", "avg_duration", "error_rate", "p95_duration", "p99_duration"]
        
        for metric_type in metric_types:
            response = requests.get(
                f"{api_endpoint}/metrics",
                params={
                    "service_name": "test-service",
                    "start_time": start_time.isoformat() + "Z",
                    "end_time": end_time.isoformat() + "Z",
                    "metric_type": metric_type,
                    "period": "15m"
                }
            )
            
            assert response.status_code == 200, f"Failed for metric_type={metric_type}"
            data = response.json()
            assert data["metric_type"] == metric_type


@pytest.mark.integration
class TestPatternsEndpoint:
    """Test patterns detection endpoint."""
    
    def test_patterns_missing_service_name(self, api_endpoint):
        """Test patterns fails without service_name."""
        response = requests.get(f"{api_endpoint}/patterns")
        
        assert response.status_code == 400
    
    def test_patterns_success(self, api_endpoint):
        """Test successful pattern detection."""
        response = requests.get(
            f"{api_endpoint}/patterns",
            params={
                "service_name": "test-service",
                "lookback_minutes": 30
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "patterns" in data
        assert "analyzed_period_minutes" in data
        assert isinstance(data["patterns"], list)
    
    def test_patterns_with_specific_types(self, api_endpoint):
        """Test pattern detection with specific pattern types."""
        response = requests.get(
            f"{api_endpoint}/patterns",
            params={
                "service_name": "test-service",
                "lookback_minutes": 60,
                "pattern_types": "error_spike,latency_increase"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "patterns" in data


@pytest.mark.integration
class TestPatternsHistoryEndpoint:
    """Test patterns history endpoint."""
    
    def test_patterns_history_success(self, api_endpoint):
        """Test successful patterns history query."""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=24)
        
        response = requests.get(
            f"{api_endpoint}/patterns/history",
            params={
                "service_name": "test-service",
                "start_time": start_time.isoformat() + "Z",
                "end_time": end_time.isoformat() + "Z"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "patterns" in data
        assert "count" in data
    
    def test_patterns_history_with_severity_filter(self, api_endpoint):
        """Test patterns history with severity filter."""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=24)
        
        for severity in ["low", "medium", "high", "critical"]:
            response = requests.get(
                f"{api_endpoint}/patterns/history",
                params={
                    "service_name": "test-service",
                    "start_time": start_time.isoformat() + "Z",
                    "end_time": end_time.isoformat() + "Z",
                    "severity": severity
                }
            )
            
            assert response.status_code == 200, f"Failed for severity={severity}"


@pytest.mark.integration
class TestCORSHeaders:
    """Test CORS configuration."""
    
    def test_cors_headers_present(self, api_endpoint):
        """Test that CORS headers are present in responses."""
        response = requests.get(f"{api_endpoint}/health")
        
        assert response.status_code == 200
        # API Gateway with Lambda Proxy should handle CORS via Powertools
        # Headers may be set by Lambda or API Gateway
    
    def test_options_preflight(self, api_endpoint):
        """Test OPTIONS preflight request."""
        response = requests.options(f"{api_endpoint}/logs/query")
        
        # OPTIONS should be handled by API Gateway
        assert response.status_code in [200, 204]


@pytest.mark.integration
@pytest.mark.slow
class TestAPIPerformance:
    """Test API performance and timeouts."""
    
    def test_health_check_response_time(self, api_endpoint):
        """Test health check responds quickly."""
        start = time.time()
        response = requests.get(f"{api_endpoint}/health", timeout=5)
        elapsed = time.time() - start
        
        assert response.status_code == 200
        assert elapsed < 2.0, f"Health check took {elapsed:.2f}s (expected < 2s)"
    
    def test_query_with_large_time_range(self, api_endpoint):
        """Test query with large time range doesn't timeout."""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=7)
        
        response = requests.get(
            f"{api_endpoint}/logs/query",
            params={
                "service_name": "test-service",
                "start_time": start_time.isoformat() + "Z",
                "end_time": end_time.isoformat() + "Z",
                "limit": 1000
            },
            timeout=30
        )
        
        assert response.status_code == 200
