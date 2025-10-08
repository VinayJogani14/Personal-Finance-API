# analytics-service/app/config.py
"""Configuration for Analytics Service"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    REDIS_URL: str = "redis://redis:6379"
    TRANSACTION_SERVICE_URL: str = "http://transaction-service:8002"
    SERVICE_NAME: str = "analytics-service"
    SERVICE_PORT: int = 8004
    
    class Config:
        env_file = ".env"


settings = Settings()

