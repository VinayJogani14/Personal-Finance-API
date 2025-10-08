"""
Configuration for Auth Service
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings"""
    
    # Database
    DATABASE_URL: str = "postgresql://financeuser:financepass@postgres:5432/finance_auth"
    
    # JWT
    SECRET_KEY: str = "1zKRVLlhhKcMe0hWGSRZHjnmHLY5XKShzeASAjaYWz4"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    
    # Service
    SERVICE_NAME: str = "auth-service"
    SERVICE_PORT: int = 8001
    
    class Config:
        env_file = ".env"


settings = Settings()