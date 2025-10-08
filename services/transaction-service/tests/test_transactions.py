"""
Unit tests for Transaction Service
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import date, timedelta
from app.main import app
from app.database import Base, get_db
from app import models

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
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
    """Reset database before each test"""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


@pytest.fixture
def mock_user_id(monkeypatch):
    """Mock user authentication"""
    def mock_get_user_id(request):
        return 1
    
    from app import main
    monkeypatch.setattr(main, "get_user_id", mock_get_user_id)
    return 1


def test_health_check():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_create_transaction(mock_user_id):
    """Test transaction creation"""
    response = client.post(
        "/api/transactions",
        json={
            "type": "expense",
            "amount": 50.99,
            "category": "food",
            "description": "Grocery shopping",
            "date": str(date.today())
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["amount"] == 50.99
    assert data["category"] == "food"
    assert data["type"] == "expense"


def test_create_transaction_invalid_amount(mock_user_id):
    """Test transaction creation with invalid amount"""
    response = client.post(
        "/api/transactions",
        json={
            "type": "expense",
            "amount": -50.00,
            "category": "food",
            "date": str(date.today())
        }
    )
    assert response.status_code == 422


def test_get_transactions(mock_user_id):
    """Test getting transactions"""
    # Create test transactions
    for i in range(5):
        client.post(
            "/api/transactions",
            json={
                "type": "expense" if i % 2 == 0 else "income",
                "amount": 100.0 + i,
                "category": "test",
                "date": str(date.today() - timedelta(days=i))
            }
        )
    
    response = client.get("/api/transactions")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 5


def test_get_transactions_with_filters(mock_user_id):
    """Test getting transactions with filters"""
    # Create test data
    client.post("/api/transactions", json={
        "type": "expense",
        "amount": 50.0,
        "category": "food",
        "date": str(date.today())
    })
    client.post("/api/transactions", json={
        "type": "income",
        "amount": 100.0,
        "category": "salary",
        "date": str(date.today())
    })
    
    # Filter by type
    response = client.get("/api/transactions?transaction_type=expense")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["type"] == "expense"
    
    # Filter by category
    response = client.get("/api/transactions?category=food")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["category"] == "food"


def test_get_transaction_by_id(mock_user_id):
    """Test getting specific transaction"""
    # Create transaction
    create_response = client.post(
        "/api/transactions",
        json={
            "type": "expense",
            "amount": 50.0,
            "category": "food",
            "date": str(date.today())
        }
    )
    transaction_id = create_response.json()["id"]
    
    # Get transaction
    response = client.get(f"/api/transactions/{transaction_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == transaction_id


def test_get_nonexistent_transaction(mock_user_id):
    """Test getting non-existent transaction"""
    response = client.get("/api/transactions/9999")
    assert response.status_code == 404


def test_update_transaction(mock_user_id):
    """Test updating transaction"""
    # Create transaction
    create_response = client.post(
        "/api/transactions",
        json={
            "type": "expense",
            "amount": 50.0,
            "category": "food",
            "date": str(date.today())
        }
    )
    transaction_id = create_response.json()["id"]
    
    # Update transaction
    response = client.put(
        f"/api/transactions/{transaction_id}",
        json={
            "amount": 75.0,
            "category": "groceries"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["amount"] == 75.0
    assert data["category"] == "groceries"


def test_delete_transaction(mock_user_id):
    """Test deleting transaction"""
    # Create transaction
    create_response = client.post(
        "/api/transactions",
        json={
            "type": "expense",
            "amount": 50.0,
            "category": "food",
            "date": str(date.today())
        }
    )
    transaction_id = create_response.json()["id"]
    
    # Delete transaction
    response = client.delete(f"/api/transactions/{transaction_id}")
    assert response.status_code == 204
    
    # Verify deletion
    response = client.get(f"/api/transactions/{transaction_id}")
    assert response.status_code == 404


def test_transaction_summary(mock_user_id):
    """Test transaction summary calculation"""
    # Create test data
    client.post("/api/transactions", json={
        "type": "income",
        "amount": 1000.0,
        "category": "salary",
        "date": str(date.today())
    })
    client.post("/api/transactions", json={
        "type": "expense",
        "amount": 300.0,
        "category": "rent",
        "date": str(date.today())
    })
    client.post("/api/transactions", json={
        "type": "expense",
        "amount": 100.0,
        "category": "food",
        "date": str(date.today())
    })
    
    # Get summary
    response = client.get("/api/transactions/summary/all")
    assert response.status_code == 200
    data = response.json()
    assert data["total_income"] == 1000.0
    assert data["total_expense"] == 400.0
    assert data["balance"] == 600.0
    assert data["transaction_count"] == 3


def test_transaction_summary_with_date_filter(mock_user_id):
    """Test transaction summary with date filters"""
    today = date.today()
    yesterday = today - timedelta(days=1)
    
    # Create transactions on different dates
    client.post("/api/transactions", json={
        "type": "income",
        "amount": 500.0,
        "category": "salary",
        "date": str(yesterday)
    })
    client.post("/api/transactions", json={
        "type": "expense",
        "amount": 100.0,
        "category": "food",
        "date": str(today)
    })
    
    # Get summary for today only
    response = client.get(f"/api/transactions/summary/all?start_date={today}&end_date={today}")
    assert response.status_code == 200
    data = response.json()
    assert data["total_expense"] == 100.0
    assert data["total_income"] == 0.0


def test_pagination(mock_user_id):
    """Test transaction pagination"""
    # Create 15 transactions
    for i in range(15):
        client.post("/api/transactions", json={
            "type": "expense",
            "amount": 10.0 + i,
            "category": "test",
            "date": str(date.today())
        })
    
    # Get first page
    response = client.get("/api/transactions?skip=0&limit=10")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 10
    
    # Get second page
    response = client.get("/api/transactions?skip=10&limit=10")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 5


@pytest.mark.parametrize("transaction_type,amount,category", [
    ("expense", 100.0, "food"),
    ("income", 500.0, "salary"),
    ("expense", 25.50, "transport"),
    ("income", 1000.0, "bonus"),
])
def test_create_various_transactions(mock_user_id, transaction_type, amount, category):
    """Test creating various types of transactions"""
    response = client.post(
        "/api/transactions",
        json={
            "type": transaction_type,
            "amount": amount,
            "category": category,
            "date": str(date.today())
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["type"] == transaction_type
    assert data["amount"] == amount
    assert data["category"] == category


def test_concurrent_transactions(mock_user_id):
    """Test creating multiple transactions concurrently"""
    import concurrent.futures
    
    def create_transaction(i):
        return client.post(
            "/api/transactions",
            json={
                "type": "expense",
                "amount": float(i),
                "category": "test",
                "date": str(date.today())
            }
        )
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(create_transaction, i) for i in range(20)]
        results = [f.result() for f in concurrent.futures.as_completed(futures)]
    
    assert all(r.status_code == 201 for r in results)
    
    # Verify all transactions were created
    response = client.get("/api/transactions")
    assert len(response.json()) == 20