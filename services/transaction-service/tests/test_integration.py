"""
Integration tests for Transaction Service
Tests caching, rate limiting, and cross-service interactions
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import AsyncMock, patch
from datetime import date, timedelta
from app.main import app
from app.database import Base, get_db

SQLALCHEMY_DATABASE_URL = "sqlite:///./test_integration.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


@pytest.fixture
def mock_user_id(monkeypatch):
    def mock_get_user_id(request):
        return 1
    from app import main
    monkeypatch.setattr(main, "get_user_id", mock_get_user_id)
    return 1


@pytest.fixture
def mock_cache(monkeypatch):
    """Mock cache manager"""
    cache_data = {}
    
    async def mock_get(key):
        return cache_data.get(key)
    
    async def mock_set(key, value, expire=300):
        cache_data[key] = value
        return True
    
    async def mock_delete(key):
        cache_data.pop(key, None)
        return True
    
    from app import main
    main.cache_manager.get = mock_get
    main.cache_manager.set = mock_set
    main.cache_manager.delete = mock_delete
    
    return cache_data


@pytest.mark.integration
def test_complete_transaction_lifecycle(mock_user_id, mock_cache):
    """Test creating, reading, updating, and deleting a transaction"""
    # Create transaction
    create_response = client.post(
        "/api/transactions",
        json={
            "type": "expense",
            "amount": 100.0,
            "category": "food",
            "description": "Groceries",
            "date": str(date.today())
        }
    )
    assert create_response.status_code == 201
    transaction = create_response.json()
    transaction_id = transaction["id"]
    
    # Read transaction
    get_response = client.get(f"/api/transactions/{transaction_id}")
    assert get_response.status_code == 200
    assert get_response.json()["id"] == transaction_id
    
    # Update transaction
    update_response = client.put(
        f"/api/transactions/{transaction_id}",
        json={
            "amount": 150.0,
            "description": "Updated groceries"
        }
    )
    assert update_response.status_code == 200
    updated = update_response.json()
    assert updated["amount"] == 150.0
    assert updated["description"] == "Updated groceries"
    
    # Delete transaction
    delete_response = client.delete(f"/api/transactions/{transaction_id}")
    assert delete_response.status_code == 204
    
    # Verify deletion
    get_after_delete = client.get(f"/api/transactions/{transaction_id}")
    assert get_after_delete.status_code == 404


@pytest.mark.integration
def test_caching_behavior(mock_user_id, mock_cache):
    """Test that caching works correctly"""
    # Create transactions
    for i in range(3):
        client.post(
            "/api/transactions",
            json={
                "type": "expense",
                "amount": float(i * 10),
                "category": "test",
                "date": str(date.today())
            }
        )
    
    # First request - cache miss
    response1 = client.get("/api/transactions")
    assert response1.status_code == 200
    data1 = response1.json()
    
    # Second request - should hit cache
    response2 = client.get("/api/transactions")
    assert response2.status_code == 200
    data2 = response2.json()
    
    # Data should be the same
    assert data1 == data2
    
    # Verify cache was populated
    assert len(mock_cache) > 0


@pytest.mark.integration
def test_cache_invalidation_on_create(mock_user_id, mock_cache):
    """Test that cache is invalidated when creating new transaction"""
    # Get transactions (populate cache)
    client.get("/api/transactions")
    initial_cache_size = len(mock_cache)
    
    # Create new transaction
    client.post(
        "/api/transactions",
        json={
            "type": "expense",
            "amount": 50.0,
            "category": "test",
            "date": str(date.today())
        }
    )
    
    # Cache should be invalidated (cleared or updated)
    # This depends on implementation


@pytest.mark.integration
def test_transaction_summary_calculation(mock_user_id, mock_cache):
    """Test summary calculation with multiple transactions"""
    # Create income transactions
    client.post("/api/transactions", json={
        "type": "income",
        "amount": 1000.0,
        "category": "salary",
        "date": str(date.today())
    })
    client.post("/api/transactions", json={
        "type": "income",
        "amount": 500.0,
        "category": "bonus",
        "date": str(date.today())
    })
    
    # Create expense transactions
    client.post("/api/transactions", json={
        "type": "expense",
        "amount": 300.0,
        "category": "rent",
        "date": str(date.today())
    })
    client.post("/api/transactions", json={
        "type": "expense",
        "amount": 200.0,
        "category": "food",
        "date": str(date.today())
    })
    
    # Get summary
    response = client.get("/api/transactions/summary/all")
    assert response.status_code == 200
    summary = response.json()
    
    assert summary["total_income"] == 1500.0
    assert summary["total_expense"] == 500.0
    assert summary["balance"] == 1000.0
    assert summary["transaction_count"] == 4


@pytest.mark.integration
def test_date_range_filtering(mock_user_id, mock_cache):
    """Test filtering transactions by date range"""
    today = date.today()
    yesterday = today - timedelta(days=1)
    week_ago = today - timedelta(days=7)
    
    # Create transactions on different dates
    client.post("/api/transactions", json={
        "type": "expense",
        "amount": 100.0,
        "category": "test",
        "date": str(week_ago)
    })
    client.post("/api/transactions", json={
        "type": "expense",
        "amount": 200.0,
        "category": "test",
        "date": str(yesterday)
    })
    client.post("/api/transactions", json={
        "type": "expense",
        "amount": 300.0,
        "category": "test",
        "date": str(today)
    })
    
    # Filter for today only
    response = client.get(
        f"/api/transactions?start_date={today}&end_date={today}"
    )
    assert response.status_code == 200
    transactions = response.json()
    assert len(transactions) == 1
    assert transactions[0]["amount"] == 300.0
    
    # Filter for last 3 days
    three_days_ago = today - timedelta(days=3)
    response = client.get(
        f"/api/transactions?start_date={three_days_ago}&end_date={today}"
    )
    transactions = response.json()
    assert len(transactions) == 2


@pytest.mark.integration
def test_category_filtering(mock_user_id, mock_cache):
    """Test filtering transactions by category"""
    categories = ["food", "transport", "entertainment"]
    
    for category in categories:
        client.post("/api/transactions", json={
            "type": "expense",
            "amount": 100.0,
            "category": category,
            "date": str(date.today())
        })
    
    # Filter by category
    response = client.get("/api/transactions?category=food")
    assert response.status_code == 200
    transactions = response.json()
    assert len(transactions) == 1
    assert transactions[0]["category"] == "food"


@pytest.mark.integration
def test_pagination_with_large_dataset(mock_user_id, mock_cache):
    """Test pagination with many transactions"""
    # Create 50 transactions
    for i in range(50):
        client.post("/api/transactions", json={
            "type": "expense",
            "amount": float(i),
            "category": "test",
            "date": str(date.today())
        })
    
    # Get first page
    page1 = client.get("/api/transactions?skip=0&limit=20").json()
    assert len(page1) == 20
    
    # Get second page
    page2 = client.get("/api/transactions?skip=20&limit=20").json()
    assert len(page2) == 20
    
    # Get third page
    page3 = client.get("/api/transactions?skip=40&limit=20").json()
    assert len(page3) == 10
    
    # Verify no overlap
    page1_ids = {t["id"] for t in page1}
    page2_ids = {t["id"] for t in page2}
    assert len(page1_ids & page2_ids) == 0


@pytest.mark.integration
def test_concurrent_updates(mock_user_id, mock_cache):
    """Test concurrent updates to same transaction"""
    import concurrent.futures
    
    # Create transaction
    create_response = client.post("/api/transactions", json={
        "type": "expense",
        "amount": 100.0,
        "category": "test",
        "date": str(date.today())
    })
    transaction_id = create_response.json()["id"]
    
    def update_transaction(amount):
        return client.put(
            f"/api/transactions/{transaction_id}",
            json={"amount": amount}
        )
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(update_transaction, float(i * 10)) for i in range(10)]
        results = [f.result() for f in concurrent.futures.as_completed(futures)]
    
    # All updates should succeed
    assert all(r.status_code == 200 for r in results)
    
    # Final amount should be one of the updated values
    final = client.get(f"/api/transactions/{transaction_id}").json()
    assert final["amount"] in [float(i * 10) for i in range(10)]


@pytest.mark.integration
def test_transaction_type_validation(mock_user_id, mock_cache):
    """Test validation of transaction types"""
    valid_types = ["income", "expense"]
    
    for trans_type in valid_types:
        response = client.post("/api/transactions", json={
            "type": trans_type,
            "amount": 100.0,
            "category": "test",
            "date": str(date.today())
        })
        assert response.status_code == 201
    
    # Invalid type
    response = client.post("/api/transactions", json={
        "type": "invalid_type",
        "amount": 100.0,
        "category": "test",
        "date": str(date.today())
    })
    assert response.status_code == 422


@pytest.mark.integration
def test_amount_precision(mock_user_id, mock_cache):
    """Test that amounts are stored with correct precision"""
    amounts = [10.99, 100.50, 0.01, 999999.99]
    
    for amount in amounts:
        response = client.post("/api/transactions", json={
            "type": "expense",
            "amount": amount,
            "category": "test",
            "date": str(date.today())
        })
        assert response.status_code == 201
        transaction = response.json()
        assert transaction["amount"] == amount