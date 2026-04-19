"""
Shared test configuration and fixtures for all tests.
"""

import pytest
from typing import Generator, Any


@pytest.fixture
def sample_config() -> dict[str, Any]:
    """Sample configuration for testing."""
    return {
        "test": True,
    }


@pytest.fixture
def mock_env_vars(monkeypatch: pytest.MonkeyPatch) -> None:
    """Mock environment variables for testing."""
    # Add test environment variables here as needed
    pass

