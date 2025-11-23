"""Unit tests for health check handler."""

import pytest
from lambda_function import health_check


def test_health_check_returns_healthy_status():
    """Test that health check returns correct status."""
    response = health_check()
    
    assert response is not None
    assert "status" in response
    assert response["status"] == "healthy"


def test_health_check_includes_service_name():
    """Test that health check includes service identifier."""
    response = health_check()
    
    assert "service" in response
    assert response["service"] == "observability-api"


def test_health_check_response_structure():
    """Test health check response has expected structure."""
    response = health_check()
    
    assert isinstance(response, dict)
    assert len(response) == 2
    assert all(key in response for key in ["status", "service"])
