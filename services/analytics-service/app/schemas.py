# analytics-service/app/schemas.py
"""Pydantic schemas for Analytics Service"""
from pydantic import BaseModel
from typing import List, Dict


class CategorySpending(BaseModel):
    category: str
    total: float
    percentage: float
    transaction_count: int


class CategoryAnalytics(BaseModel):
    categories: List[CategorySpending]
    total_spending: float


class TrendDataPoint(BaseModel):
    period: str
    income: float
    expense: float
    balance: float


class TrendAnalytics(BaseModel):
    trends: List[TrendDataPoint]
    average_income: float
    average_expense: float


class AnalyticsSummary(BaseModel):
    total_income: float
    total_expense: float
    balance: float
    top_category: str
    top_category_amount: float
    transaction_count: int
    average_transaction: float