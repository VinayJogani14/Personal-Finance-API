# analytics-service/app/analytics.py
"""Analytics calculation logic"""
import httpx
from typing import Optional, List, Dict
from datetime import date, datetime, timedelta
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)

TRANSACTION_SERVICE_URL = "http://transaction-service:8002"


async def get_transactions(user_id: int, start_date: Optional[date] = None, end_date: Optional[date] = None):
    """Fetch transactions from transaction service"""
    try:
        async with httpx.AsyncClient() as client:
            params = {}
            if start_date:
                params["start_date"] = start_date.isoformat()
            if end_date:
                params["end_date"] = end_date.isoformat()
            
            response = await client.get(
                f"{TRANSACTION_SERVICE_URL}/api/transactions",
                params=params,
                headers={"X-User-ID": str(user_id)},
                timeout=10.0
            )
            return response.json() if response.status_code == 200 else []
    except Exception as e:
        logger.error(f"Error fetching transactions: {e}")
        return []


async def get_spending_by_category(user_id: int, start_date: Optional[date], end_date: Optional[date]):
    """Calculate spending by category"""
    from . import schemas
    
    transactions = await get_transactions(user_id, start_date, end_date)
    
    category_totals = defaultdict(lambda: {"total": 0.0, "count": 0})
    total_spending = 0.0
    
    for t in transactions:
        if t.get("type") == "expense":
            category = t.get("category", "uncategorized")
            amount = t.get("amount", 0)
            category_totals[category]["total"] += amount
            category_totals[category]["count"] += 1
            total_spending += amount
    
    categories = []
    for cat, data in sorted(category_totals.items(), key=lambda x: x[1]["total"], reverse=True):
        categories.append(schemas.CategorySpending(
            category=cat,
            total=round(data["total"], 2),
            percentage=round((data["total"] / total_spending * 100) if total_spending > 0 else 0, 2),
            transaction_count=data["count"]
        ))
    
    return schemas.CategoryAnalytics(
        categories=categories,
        total_spending=round(total_spending, 2)
    )


async def get_spending_trends(user_id: int, period: str, months: int):
    """Calculate spending trends over time"""
    from . import schemas
    
    end_date = date.today()
    start_date = end_date - timedelta(days=months * 30)
    
    transactions = await get_transactions(user_id, start_date, end_date)
    
    # Group by period
    period_data = defaultdict(lambda: {"income": 0.0, "expense": 0.0})
    
    for t in transactions:
        t_date = datetime.fromisoformat(t["date"]).date() if isinstance(t["date"], str) else t["date"]
        period_key = t_date.strftime("%Y-%m") if period == "monthly" else t_date.strftime("%Y-W%W")
        
        if t["type"] == "income":
            period_data[period_key]["income"] += t["amount"]
        else:
            period_data[period_key]["expense"] += t["amount"]
    
    trends = []
    for period_key in sorted(period_data.keys()):
        data = period_data[period_key]
        trends.append(schemas.TrendDataPoint(
            period=period_key,
            income=round(data["income"], 2),
            expense=round(data["expense"], 2),
            balance=round(data["income"] - data["expense"], 2)
        ))
    
    avg_income = sum(t.income for t in trends) / len(trends) if trends else 0
    avg_expense = sum(t.expense for t in trends) / len(trends) if trends else 0
    
    return schemas.TrendAnalytics(
        trends=trends,
        average_income=round(avg_income, 2),
        average_expense=round(avg_expense, 2)
    )


async def get_analytics_summary(user_id: int, start_date: Optional[date], end_date: Optional[date]):
    """Get comprehensive analytics summary"""
    from . import schemas
    
    transactions = await get_transactions(user_id, start_date, end_date)
    
    total_income = 0.0
    total_expense = 0.0
    category_spending = defaultdict(float)
    
    for t in transactions:
        if t["type"] == "income":
            total_income += t["amount"]
        else:
            total_expense += t["amount"]
            category_spending[t["category"]] += t["amount"]
    
    top_category = max(category_spending.items(), key=lambda x: x[1]) if category_spending else ("N/A", 0.0)
    avg_transaction = (total_income + total_expense) / len(transactions) if transactions else 0
    
    return schemas.AnalyticsSummary(
        total_income=round(total_income, 2),
        total_expense=round(total_expense, 2),
        balance=round(total_income - total_expense, 2),
        top_category=top_category[0],
        top_category_amount=round(top_category[1], 2),
        transaction_count=len(transactions),
        average_transaction=round(avg_transaction, 2)
    )