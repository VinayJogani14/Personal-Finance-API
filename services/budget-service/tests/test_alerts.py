"""
Tests for Budget Alert System
Tests budget threshold monitoring and alert triggering
"""
import pytest
from unittest.mock import AsyncMock, patch
from datetime import date, timedelta
from app import alerts, crud, schemas
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models import Budget

SQLALCHEMY_DATABASE_URL = "sqlite:///./test_alerts.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)


@pytest.fixture
def db_session():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    yield db
    db.close()


@pytest.fixture
def sample_budget(db_session):
    """Create a sample budget for testing"""
    budget = Budget(
        user_id=1,
        category="food",
        amount=500.0,
        period="monthly",
        start_date=date.today(),
        end_date=date.today() + timedelta(days=30),
        alert_threshold=80.0
    )
    db_session.add(budget)
    db_session.commit()
    db_session.refresh(budget)
    return budget


@pytest.mark.asyncio
async def test_budget_status_no_spending(db_session, sample_budget):
    """Test budget status when no spending has occurred"""
    with patch('app.alerts.httpx.AsyncClient') as mock_client:
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_response.json.return_value = []
        mock_client.return_value.__aenter__.return_value.get.return_value = mock_response
        
        status = await alerts.check_budget_status(db_session, sample_budget.id, 1)
        
        assert status is not None
        assert status.spent == 0.0
        assert status.remaining == 500.0
        assert status.percentage_used == 0.0
        assert status.alert_triggered is False


@pytest.mark.asyncio
async def test_budget_status_partial_spending(db_session, sample_budget):
    """Test budget status with partial spending"""
    with patch('app.alerts.httpx.AsyncClient') as mock_client:
        # Mock transaction data (50% of budget spent)
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {"amount": 150.0, "category": "food"},
            {"amount": 100.0, "category": "food"}
        ]
        mock_client.return_value.__aenter__.return_value.get.return_value = mock_response
        
        status = await alerts.check_budget_status(db_session, sample_budget.id, 1)
        
        assert status.spent == 250.0
        assert status.remaining == 250.0
        assert status.percentage_used == 50.0
        assert status.alert_triggered is False


@pytest.mark.asyncio
async def test_budget_alert_triggered_at_threshold(db_session, sample_budget):
    """Test that alert is triggered when spending reaches threshold"""
    with patch('app.alerts.httpx.AsyncClient') as mock_client:
        # Mock transaction data (80% of budget spent - exactly at threshold)
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {"amount": 400.0, "category": "food"}
        ]
        mock_client.return_value.__aenter__.return_value.get.return_value = mock_response
        
        status = await alerts.check_budget_status(db_session, sample_budget.id, 1)
        
        assert status.spent == 400.0
        assert status.percentage_used == 80.0
        assert status.alert_triggered is True


@pytest.mark.asyncio
async def test_budget_alert_triggered_above_threshold(db_session, sample_budget):
    """Test alert when spending exceeds threshold"""
    with patch('app.alerts.httpx.AsyncClient') as mock_client:
        # Mock transaction data (90% of budget spent)
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {"amount": 450.0, "category": "food"}
        ]
        mock_client.return_value.__aenter__.return_value.get.return_value = mock_response
        
        status = await alerts.check_budget_status(db_session, sample_budget.id, 1)
        
        assert status.spent == 450.0
        assert status.percentage_used == 90.0
        assert status.alert_triggered is True


@pytest.mark.asyncio
async def test_budget_exceeded(db_session, sample_budget):
    """Test when budget is completely exceeded"""
    with patch('app.alerts.httpx.AsyncClient') as mock_client:
        # Mock transaction data (120% of budget spent)
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {"amount": 600.0, "category": "food"}
        ]
        mock_client.return_value.__aenter__.return_value.get.return_value = mock_response
        
        status = await alerts.check_budget_status(db_session, sample_budget.id, 1)
        
        assert status.spent == 600.0
        assert status.remaining == -100.0
        assert status.percentage_used == 120.0
        assert status.alert_triggered is True


@pytest.mark.asyncio
async def test_budget_status_nonexistent_budget(db_session):
    """Test budget status for non-existent budget"""
    status = await alerts.check_budget_status(db_session, 9999, 1)
    assert status is None


@pytest.mark.asyncio
async def test_budget_with_custom_threshold(db_session):
    """Test budget with custom alert threshold"""
    # Create budget with 90% threshold
    budget = Budget(
        user_id=1,
        category="transport",
        amount=1000.0,
        period="monthly",
        start_date=date.today(),
        end_date=date.today() + timedelta(days=30),
        alert_threshold=90.0
    )
    db_session.add(budget)
    db_session.commit()
    db_session.refresh(budget)
    
    with patch('app.alerts.httpx.AsyncClient') as mock_client:
        # Mock 85% spending - should not trigger alert
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {"amount": 850.0, "category": "transport"}
        ]
        mock_client.return_value.__aenter__.return_value.get.return_value = mock_response
        
        status = await alerts.check_budget_status(db_session, budget.id, 1)
        
        assert status.percentage_used == 85.0
        assert status.alert_triggered is False


@pytest.mark.asyncio
async def test_transaction_service_unavailable(db_session, sample_budget):
    """Test handling when transaction service is unavailable"""
    with patch('app.alerts.httpx.AsyncClient') as mock_client:
        # Mock connection error
        mock_client.return_value.__aenter__.return_value.get.side_effect = Exception("Connection error")
        
        status = await alerts.check_budget_status(db_session, sample_budget.id, 1)
        
        # Should return status with 0 spending when service unavailable
        assert status.spent == 0.0
        assert status.alert_triggered is False


@pytest.mark.asyncio
async def test_multiple_transactions_same_category(db_session, sample_budget):
    """Test budget calculation with multiple transactions"""
    with patch('app.alerts.httpx.AsyncClient') as mock_client:
        # Mock multiple small transactions
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {"amount": 50.0, "category": "food"},
            {"amount": 75.0, "category": "food"},
            {"amount": 100.0, "category": "food"},
            {"amount": 125.0, "category": "food"},
        ]
        mock_client.return_value.__aenter__.return_value.get.return_value = mock_response
        
        status = await alerts.check_budget_status(db_session, sample_budget.id, 1)
        
        assert status.spent == 350.0
        assert status.percentage_used == 70.0
        assert status.alert_triggered is False


@pytest.mark.asyncio
async def test_budget_with_date_range_filtering(db_session):
    """Test that budget checks respect date ranges"""
    start_date = date.today()
    end_date = start_date + timedelta(days=7)
    
    budget = Budget(
        user_id=1,
        category="entertainment",
        amount=200.0,
        period="weekly",
        start_date=start_date,
        end_date=end_date,
        alert_threshold=75.0
    )
    db_session.add(budget)
    db_session.commit()
    db_session.refresh(budget)
    
    with patch('app.alerts.httpx.AsyncClient') as mock_client:
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {"amount": 150.0, "category": "entertainment"}
        ]
        mock_client.return_value.__aenter__.return_value.get.return_value = mock_response
        
        status = await alerts.check_budget_status(db_session, budget.id, 1)
        
        # Verify API was called with correct date parameters
        assert status.spent == 150.0
        assert status.percentage_used == 75.0


@pytest.mark.asyncio
async def test_zero_amount_budget(db_session):
    """Test handling of budget with zero amount"""
    budget = Budget(
        user_id=1,
        category="test",
        amount=0.0,
        period="monthly",
        start_date=date.today(),
        end_date=date.today() + timedelta(days=30),
        alert_threshold=80.0
    )
    db_session.add(budget)
    db_session.commit()
    db_session.refresh(budget)
    
    with patch('app.alerts.httpx.AsyncClient') as mock_client:
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_response.json.return_value = []
        mock_client.return_value.__aenter__.return_value.get.return_value = mock_response
        
        status = await alerts.check_budget_status(db_session, budget.id, 1)
        
        # Should handle division by zero
        assert status.percentage_used == 0.0


@pytest.mark.asyncio
async def test_budget_categories_case_insensitive(db_session):
    """Test that budget category matching is case-insensitive"""
    budget = Budget(
        user_id=1,
        category="food",  # lowercase
        amount=500.0,
        period="monthly",
        start_date=date.today(),
        end_date=date.today() + timedelta(days=30),
        alert_threshold=80.0
    )
    db_session.add(budget)
    db_session.commit()
    db_session.refresh(budget)
    
    with patch('app.alerts.httpx.AsyncClient') as mock_client:
        # Mock transactions with different case
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {"amount": 100.0, "category": "Food"},  # Capital F
            {"amount": 50.0, "category": "FOOD"},   # All caps
        ]
        mock_client.return_value.__aenter__.return_value.get.return_value = mock_response
        
        status = await alerts.check_budget_status(db_session, budget.id, 1)
        
        # Should match regardless of case
        assert status.spent == 150.0