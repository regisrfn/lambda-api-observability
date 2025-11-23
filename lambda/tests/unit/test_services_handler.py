"""Unit tests for services handler."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
from domain.entities.service import Service, ServiceStatus


@pytest.fixture
def mock_services():
    """Create mock services for testing."""
    return [
        Service(
            service_name="api-lambda-weather-forecast",
            status=ServiceStatus.ACTIVE,
            first_seen="2025-11-01T10:00:00Z",
            last_seen="2025-11-23T11:00:00Z",
            total_logs=150,
            log_group_name="/aws/lambda/api-lambda-weather-forecast",
            metadata={"version": "1.0.0"}
        ),
        Service(
            service_name="user-service",
            status=ServiceStatus.ACTIVE,
            first_seen="2025-11-20T14:00:00Z",
            last_seen="2025-11-23T10:30:00Z",
            total_logs=75,
            log_group_name="/aws/lambda/user-service"
        )
    ]


@patch('lambda_function.dynamodb_repo')
def test_list_services_without_filter(mock_repo, mock_services):
    """Test listing all services without status filter."""
    from lambda_function import list_services, app
    
    mock_repo.get_all_services.return_value = mock_services
    mock_repo.query_metrics.return_value = []
    
    # Mock current_event
    app.current_event = Mock()
    app.current_event.query_string_parameters = {}
    
    response = list_services()
    
    assert "services" in response
    assert "total" in response
    assert response["total"] == 2
    assert len(response["services"]) == 2
    mock_repo.get_all_services.assert_called_once()


@patch('lambda_function.dynamodb_repo')
def test_list_services_with_status_filter(mock_repo, mock_services):
    """Test listing services filtered by status."""
    from lambda_function import list_services, app
    
    active_services = [s for s in mock_services if s.status == ServiceStatus.ACTIVE]
    mock_repo.get_services_by_status.return_value = active_services
    mock_repo.query_metrics.return_value = []
    
    # Mock current_event
    app.current_event = Mock()
    app.current_event.query_string_parameters = {"status": "active"}
    
    response = list_services()
    
    assert response["total"] == 2
    mock_repo.get_services_by_status.assert_called_once()


@patch('lambda_function.dynamodb_repo')
def test_list_services_includes_service_metadata(mock_repo, mock_services):
    """Test that service response includes all metadata."""
    from lambda_function import list_services, app
    
    mock_repo.get_all_services.return_value = [mock_services[0]]
    mock_repo.query_metrics.return_value = []
    
    app.current_event = Mock()
    app.current_event.query_string_parameters = {}
    
    response = list_services()
    
    service_data = response["services"][0]
    assert "service_name" in service_data
    assert "status" in service_data
    assert "total_logs" in service_data
    assert "log_group_name" in service_data
    assert service_data["service_name"] == "api-lambda-weather-forecast"


@patch('lambda_function.dynamodb_repo')
def test_list_services_empty_result(mock_repo):
    """Test listing services when no services exist."""
    from lambda_function import list_services, app
    
    mock_repo.get_all_services.return_value = []
    
    app.current_event = Mock()
    app.current_event.query_string_parameters = {}
    
    response = list_services()
    
    assert response["total"] == 0
    assert response["services"] == []
