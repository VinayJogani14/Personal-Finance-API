# budget-service/app/schemas.py
"""Pydantic schemas for Budget Service"""
from pydantic import BaseModel, field_validator
from datetime import datetime, date
from typing import Optional
from enum import Enum


class BudgetPeriod(str, Enum):
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"


class BudgetCreate(BaseModel):
    category: str
    amount: float
    period: BudgetPeriod
    start_date: date
    end_date: date
    alert_threshold: Optional[float] = 80.0
    
    @field_validator('amount')
    @classmethod
    def validate_amount(cls, v):
        if v <= 0:
            raise ValueError('Amount must be positive')
        return round(v, 2)
    
    @field_validator('alert_threshold')
    @classmethod
    def validate_threshold(cls, v):
        if v and (v < 0 or v > 100):
            raise ValueError('Alert threshold must be between 0 and 100')
        return v


class BudgetUpdate(BaseModel):
    category: Optional[str] = None
    amount: Optional[float] = None
    period: Optional[BudgetPeriod] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    alert_threshold: Optional[float] = None


class BudgetResponse(BaseModel):
    id: int
    user_id: int
    category: str
    amount: float
    period: str
    start_date: date
    end_date: date
    alert_threshold: float
    created_at: datetime
    
    class Config:
        from_attributes = True


class BudgetStatus(BaseModel):
    budget: BudgetResponse
    spent: float
    remaining: float
    percentage_used: float
    alert_triggered: bool