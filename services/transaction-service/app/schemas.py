"""
Pydantic schemas for Transaction Service
"""
from pydantic import BaseModel, field_validator
from datetime import datetime, date
from typing import Optional
from enum import Enum


class TransactionType(str, Enum):
    """Transaction type enum"""
    INCOME = "income"
    EXPENSE = "expense"


class TransactionCreate(BaseModel):
    """Schema for creating a transaction"""
    type: TransactionType
    amount: float
    category: str
    description: Optional[str] = None
    date: date
    
    @field_validator('amount')
    @classmethod
    def validate_amount(cls, v):
        if v <= 0:
            raise ValueError('Amount must be positive')
        return round(v, 2)
    
    @field_validator('category')
    @classmethod
    def validate_category(cls, v):
        if len(v) < 1 or len(v) > 50:
            raise ValueError('Category must be between 1 and 50 characters')
        return v.lower()


class TransactionUpdate(BaseModel):
    """Schema for updating a transaction"""
    type: Optional[TransactionType] = None
    amount: Optional[float] = None
    category: Optional[str] = None
    description: Optional[str] = None
    date: Optional[date] = None
    
    @field_validator('amount')
    @classmethod
    def validate_amount(cls, v):
        if v is not None and v <= 0:
            raise ValueError('Amount must be positive')
        return round(v, 2) if v else v
    
    @field_validator('category')
    @classmethod
    def validate_category(cls, v):
        if v and (len(v) < 1 or len(v) > 50):
            raise ValueError('Category must be between 1 and 50 characters')
        return v.lower() if v else v


class TransactionResponse(BaseModel):
    """Schema for transaction response"""
    id: int
    user_id: int
    type: TransactionType
    amount: float
    category: str
    description: Optional[str]
    date: date
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class TransactionSummary(BaseModel):
    """Schema for transaction summary"""
    total_income: float
    total_expense: float
    balance: float
    transaction_count: int