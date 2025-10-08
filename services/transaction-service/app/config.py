"""
Configuration for Transaction Service
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    DATABASE_URL: str = "postgresql://financeuser:financepass@postgres:5432/finance_transactions"
    REDIS_URL: str = "redis://redis:6379"
    SERVICE_NAME: str = "transaction-service"
    SERVICE_PORT: int = 8002
    
    class Config:
        env_file = ".env"


settings = Settings()