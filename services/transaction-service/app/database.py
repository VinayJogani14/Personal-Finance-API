# database.py
"""Database configuration for Transaction Service"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from .config import settings

DATABASE_URL = settings.DATABASE_URL

engine = create_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    pool_recycle=3600
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """Dependency to get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# config.py
"""Configuration for Transaction Service"""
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