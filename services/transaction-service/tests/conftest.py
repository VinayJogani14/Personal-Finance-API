# services/transaction-service/tests/conftest.py
"""
Shared fixtures for transaction service tests
"""
import pytest
from unittest.mock import AsyncMock, patch


@pytest.fixture
def mock_cache_manager():
    """Mock cache manager"""
    with patch('app.main.cache_manager') as mock:
        mock.get = AsyncMock(return_value=None)
        mock.set = AsyncMock(return_value=True)
        mock.delete = AsyncMock(return_value=True)
        yield mock


@pytest.fixture
def sample_transactions():
    """Sample transaction data for testing"""
    from datetime import date
    return [
        {
            "type": "income",
            "amount": 1000.0,
            "category": "salary",
            "description": "Monthly salary",
            "date": str(date.today())
        },
        {
            "type": "expense",
            "amount": 50.0,
            "category": "food",
            "description": "Groceries",
            "date": str(date.today())
        },
        {
            "type": "expense",
            "amount": 30.0,
            "category": "transport",
            "description": "Gas",
            "date": str(date.today())
        }
    ]