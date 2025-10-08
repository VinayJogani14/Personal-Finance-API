# budget-service/app/config.py
"""Configuration for Budget Service"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://financeuser:financepass@postgres:5432/finance_budgets"
    TRANSACTION_SERVICE_URL: str = "http://transaction-service:8002"
    SERVICE_NAME: str = "budget-service"
    SERVICE_PORT: int = 8003
    
    class Config:
        env_file = ".env"


settings = Settings()