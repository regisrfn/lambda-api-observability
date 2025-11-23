"""Unit tests for query logs handler."""

import pytest
from unittest.mock import Mock, patch
from datetime import datetime
from aws_lambda_powertools.event_handler.exceptions import BadRequestError


@patch('lambda_function.query_logs_use_case')
def test_query_logs_missing_service_name(mock_use_case):
    """Test that query_logs raises error when service_name is missing."""
    from lambda_function import query_logs, app
    
    app.current_event = Mock()
    app.current_event.query_string_parameters = {
        "start_time": "2025-11-23T10:00:00Z",
        "end_time": "2025-11-23T11:00:00Z"
    }
    
    with pytest.raises(BadRequestError, match="service_name is required"):
        query_logs()


@patch('lambda_function.query_logs_use_case')
def test_query_logs_missing_time_range(mock_use_case):
    """Test that query_logs raises error when time range is missing."""
    from lambda_function import query_logs, app
    
    app.current_event = Mock()
    app.current_event.query_string_parameters = {
        "service_name": "test-service"
    }
    
    with pytest.raises(BadRequestError, match="start_time and end_time are required"):
        query_logs()


@patch('lambda_function.query_logs_use_case')
def test_query_logs_invalid_datetime_format(mock_use_case):
    """Test that query_logs raises error for invalid datetime format."""
    from lambda_function import query_logs, app
    
    app.current_event = Mock()
    app.current_event.query_string_parameters = {
        "service_name": "test-service",
        "start_time": "invalid-date",
        "end_time": "2025-11-23T11:00:00Z"
    }
    
    with pytest.raises(BadRequestError, match="Invalid datetime format"):
        query_logs()


@patch('lambda_function.query_logs_use_case')
def test_query_logs_successful_request(mock_use_case):
    """Test successful query logs request."""
    from lambda_function import query_logs, app
    from application.use_cases.query_logs_use_case import QueryLogsResponse
    from domain.entities.log_entry import LogEntry, LogLevel, LogStatus
    
    # Mock response
    mock_log = Mock(spec=LogEntry)
    mock_log.to_dict.return_value = {
        "service_name": "test-service",
        "timestamp": "2025-11-23T10:30:00Z",
        "level": "INFO",
        "message": "Test log"
    }
    
    mock_response = QueryLogsResponse(
        logs=[mock_log],
        count=1,
        next_token=None
    )
    mock_use_case.execute.return_value = mock_response
    
    app.current_event = Mock()
    app.current_event.query_string_parameters = {
        "service_name": "test-service",
        "start_time": "2025-11-23T10:00:00Z",
        "end_time": "2025-11-23T11:00:00Z"
    }
    
    response = query_logs()
    
    assert "logs" in response
    assert "count" in response
    assert response["count"] == 1
    assert len(response["logs"]) == 1
    mock_use_case.execute.assert_called_once()


@patch('lambda_function.query_logs_use_case')
def test_query_logs_with_optional_filters(mock_use_case):
    """Test query logs with optional filters (level, status, endpoint)."""
    from lambda_function import query_logs, app
    from application.use_cases.query_logs_use_case import QueryLogsResponse
    
    mock_response = QueryLogsResponse(logs=[], count=0, next_token=None)
    mock_use_case.execute.return_value = mock_response
    
    app.current_event = Mock()
    app.current_event.query_string_parameters = {
        "service_name": "test-service",
        "start_time": "2025-11-23T10:00:00Z",
        "end_time": "2025-11-23T11:00:00Z",
        "level": "ERROR",
        "status": "error",
        "endpoint": "/api/test",
        "limit": "50"
    }
    
    response = query_logs()
    
    # Verify use case was called with filters
    call_args = mock_use_case.execute.call_args[0][0]
    assert call_args.service_name == "test-service"
    assert call_args.level.value == "ERROR"
    assert call_args.status.value == "error"
    assert call_args.endpoint == "/api/test"
    assert call_args.limit == 50
