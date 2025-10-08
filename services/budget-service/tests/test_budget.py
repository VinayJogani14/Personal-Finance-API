"""
Unit tests for Budget Service
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import date, timedelta
from app.main import app
from app.database import Base, get_db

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
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


@pytest.fixture
def mock_user_id(monkeypatch):
    def mock_get_user_id(request):
        return 1
    from app import main
    monkeypatch.setattr(main, "get_user_id", mock_get_user_id)
    return 1


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_create_budget(mock_user_id):
    """Test budget creation"""
    response = client.post(
        "/api/budgets",
        json={
            "category": "food",
            "amount": 500.0,
            "period": "monthly",
            "start_date": str(date.today()),
            "end_date": str(date.today() + timedelta(days=30)),
            "alert_threshold": 80.0
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["category"] == "food"
    assert data["amount"] == 500.0
    assert data["alert_threshold"] == 80.0


def test_create_budget_invalid_amount(mock_user_id):
    """Test budget creation with invalid amount"""
    response = client.post(
        "/api/budgets",
        json={
            "category": "food",
            "amount": -100.0,
            "period": "monthly",
            "start_date": str(date.today()),
            "end_date": str(date.today() + timedelta(days=30))
        }
    )
    assert response.status_code == 422


def test_get_budgets(mock_user_id):
    """Test getting all budgets"""
    # Create test budgets
    for category in ["food", "transport", "entertainment"]:
        client.post(
            "/api/budgets",
            json={
                "category": category,
                "amount": 500.0,
                "period": "monthly",
                "start_date": str(date.today()),
                "end_date": str(date.today() + timedelta(days=30))
            }
        )
    
    response = client.get("/api/budgets")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 3


def test_get_budget_by_id(mock_user_id):
    """Test getting specific budget"""
    create_response = client.post(
        "/api/budgets",
        json={
            "category": "food",
            "amount": 500.0,
            "period": "monthly",
            "start_date": str(date.today()),
            "end_date": str(date.today() + timedelta(days=30))
        }
    )
    budget_id = create_response.json()["id"]
    
    response = client.get(f"/api/budgets/{budget_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == budget_id


def test_update_budget(mock_user_id):
    """Test updating budget"""
    create_response = client.post(
        "/api/budgets",
        json={
            "category": "food",
            "amount": 500.0,
            "period": "monthly",
            "start_date": str(date.today()),
            "end_date": str(date.today() + timedelta(days=30))
        }
    )
    budget_id = create_response.json()["id"]
    
    response = client.put(
        f"/api/budgets/{budget_id}",
        json={
            "amount": 600.0,
            "alert_threshold": 75.0
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["amount"] == 600.0
    assert data["alert_threshold"] == 75.0


def test_delete_budget(mock_user_id):
    """Test deleting budget"""
    create_response = client.post(
        "/api/budgets",
        json={
            "category": "food",
            "amount": 500.0,
            "period": "monthly",
            "start_date": str(date.today()),
            "end_date": str(date.today() + timedelta(days=30))
        }
    )
    budget_id = create_response.json()["id"]
    
    response = client.delete(f"/api/budgets/{budget_id}")
    assert response.status_code == 204
    
    # Verify deletion
    response = client.get(f"/api/budgets/{budget_id}")
    assert response.status_code == 404


@pytest.mark.parametrize("period,amount,threshold", [
    ("monthly", 1000.0, 80.0),
    ("weekly", 200.0, 85.0),
    ("yearly", 12000.0, 90.0),
])
def test_create_various_budgets(mock_user_id, period, amount, threshold):
    """Test creating various budget types"""
    response = client.post(
        "/api/budgets",
        json={
            "category": "test",
            "amount": amount,
            "period": period,
            "start_date": str(date.today()),
            "end_date": str(date.today() + timedelta(days=30)),
            "alert_threshold": threshold
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["period"] == period
    assert data["amount"] == amount
    assert data["alert_threshold"] == threshold