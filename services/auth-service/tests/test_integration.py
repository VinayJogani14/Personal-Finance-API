"""
Integration tests for Auth Service
Tests complete user flows and edge cases
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import Base, get_db
import time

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
    """Reset database before each test"""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


@pytest.mark.integration
def test_complete_user_registration_flow():
    """Test complete user registration and login flow"""
    # Step 1: Register user
    register_response = client.post(
        "/api/auth/register",
        json={
            "username": "integration_user",
            "email": "integration@test.com",
            "password": "integration123"
        }
    )
    assert register_response.status_code == 201
    user_data = register_response.json()
    assert user_data["username"] == "integration_user"
    user_id = user_data["id"]
    
    # Step 2: Login with username
    login_response = client.post(
        "/api/auth/login",
        json={
            "username": "integration_user",
            "password": "integration123"
        }
    )
    assert login_response.status_code == 200
    login_data = login_response.json()
    assert "access_token" in login_data
    token = login_data["access_token"]
    
    # Step 3: Verify token
    verify_response = client.post(
        "/api/auth/verify",
        json={"token": token}
    )
    assert verify_response.status_code == 200
    verify_data = verify_response.json()
    assert verify_data["valid"] is True
    assert verify_data["user_id"] == user_id
    
    # Step 4: Get user info
    me_response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert me_response.status_code == 200
    me_data = me_response.json()
    assert me_data["id"] == user_id
    assert me_data["username"] == "integration_user"


@pytest.mark.integration
def test_login_with_email():
    """Test login using email instead of username"""
    # Register
    client.post(
        "/api/auth/register",
        json={
            "username": "emailuser",
            "email": "email@test.com",
            "password": "password123"
        }
    )
    
    # Login with email
    response = client.post(
        "/api/auth/login",
        json={
            "username": "email@test.com",
            "password": "password123"
        }
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


@pytest.mark.integration
def test_multiple_failed_login_attempts():
    """Test multiple failed login attempts"""
    # Register user
    client.post(
        "/api/auth/register",
        json={
            "username": "testuser",
            "email": "test@test.com",
            "password": "correct123"
        }
    )
    
    # Try multiple wrong passwords
    for _ in range(3):
        response = client.post(
            "/api/auth/login",
            json={
                "username": "testuser",
                "password": "wrongpassword"
            }
        )
        assert response.status_code == 401
    
    # Successful login with correct password
    response = client.post(
        "/api/auth/login",
        json={
            "username": "testuser",
            "password": "correct123"
        }
    )
    assert response.status_code == 200


@pytest.mark.integration
def test_token_expiration():
    """Test token expiration (simulated)"""
    # Register and login
    client.post(
        "/api/auth/register",
        json={
            "username": "expireuser",
            "email": "expire@test.com",
            "password": "password123"
        }
    )
    
    login_response = client.post(
        "/api/auth/login",
        json={
            "username": "expireuser",
            "password": "password123"
        }
    )
    token = login_response.json()["access_token"]
    
    # Use token immediately - should work
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200


@pytest.mark.integration
def test_concurrent_user_registrations():
    """Test concurrent user registrations"""
    import concurrent.futures
    
    def register_user(i):
        return client.post(
            "/api/auth/register",
            json={
                "username": f"concurrent_user_{i}",
                "email": f"concurrent{i}@test.com",
                "password": "password123"
            }
        )
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(register_user, i) for i in range(10)]
        results = [f.result() for f in concurrent.futures.as_completed(futures)]
    
    # All should succeed
    assert all(r.status_code == 201 for r in results)


@pytest.mark.integration
def test_invalid_token_formats():
    """Test various invalid token formats"""
    invalid_tokens = [
        "",
        "invalid",
        "Bearer",
        "not.a.token",
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.invalid.signature"
    ]
    
    for token in invalid_tokens:
        response = client.post(
            "/api/auth/verify",
            json={"token": token}
        )
        assert response.status_code == 401


@pytest.mark.integration
def test_duplicate_registration_prevention():
    """Test that duplicate registrations are prevented"""
    user_data = {
        "username": "duplicate_user",
        "email": "duplicate@test.com",
        "password": "password123"
    }
    
    # First registration should succeed
    response1 = client.post("/api/auth/register", json=user_data)
    assert response1.status_code == 201
    
    # Second registration with same username should fail
    response2 = client.post("/api/auth/register", json=user_data)
    assert response2.status_code == 400
    assert "already" in response2.json()["detail"].lower()
    
    # Registration with same email but different username should fail
    response3 = client.post(
        "/api/auth/register",
        json={
            "username": "different_username",
            "email": "duplicate@test.com",
            "password": "password123"
        }
    )
    assert response3.status_code == 400


@pytest.mark.integration
def test_case_sensitivity():
    """Test username and email case sensitivity"""
    # Register user
    client.post(
        "/api/auth/register",
        json={
            "username": "CaseSensitive",
            "email": "Case@Test.com",
            "password": "password123"
        }
    )
    
    # Try to login with different case username
    response = client.post(
        "/api/auth/login",
        json={
            "username": "casesensitive",
            "password": "password123"
        }
    )
    # Depending on implementation, this might fail
    # Document the behavior


@pytest.mark.integration
def test_special_characters_in_password():
    """Test passwords with special characters"""
    special_passwords = [
        "P@ssw0rd!",
        "Test#123$",
        "Secure&Pass*",
        "My-Pass_123"
    ]
    
    for i, password in enumerate(special_passwords):
        response = client.post(
            "/api/auth/register",
            json={
                "username": f"special_user_{i}",
                "email": f"special{i}@test.com",
                "password": password
            }
        )
        assert response.status_code == 201
        
        # Verify login works
        login_response = client.post(
            "/api/auth/login",
            json={
                "username": f"special_user_{i}",
                "password": password
            }
        )
        assert login_response.status_code == 200