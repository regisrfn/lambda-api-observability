"""Test configuration and fixtures."""

import pytest
import os
from datetime import datetime, timedelta


@pytest.fixture
def sample_log_entry():
    """Sample log entry for testing."""
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "service_name": "test-service",
        "trace_id": "test-trace-123",
        "level": "INFO",
        "message": "Test log message",
        "duration_ms": 125,
        "status": "success",
        "endpoint": "/api/test",
        "metadata": {"test": True}
    }


@pytest.fixture
def time_range():
    """Sample time range for testing."""
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=1)
    return start_time, end_time


@pytest.fixture
def mock_dynamodb_table(mocker):
    """Mock DynamoDB table for unit tests."""
    mock_table = mocker.Mock()
    mock_table.put_item = mocker.Mock(return_value={})
    mock_table.get_item = mocker.Mock(return_value={'Item': {}})
    mock_table.query = mocker.Mock(return_value={'Items': []})
    return mock_table


# Mark tests as unit or integration
def pytest_configure(config):
    config.addinivalue_line("markers", "unit: Unit tests")
    config.addinivalue_line("markers", "integration: Integration tests")
