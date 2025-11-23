"""Integration tests configuration."""

import pytest


def pytest_configure(config):
    """Configure pytest markers."""
    config.addinivalue_line("markers", "integration: Integration tests that require deployed API")
    config.addinivalue_line("markers", "slow: Slow running tests")
