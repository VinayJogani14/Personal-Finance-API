# budget-service/app/alerts.py
"""Budget alert system"""
import httpx
from sqlalchemy.orm import Session
from . import crud, schemas
import logging

logger = logging.getLogger(__name__)

TRANSACTION_SERVICE_URL = "http://transaction-service:8002"


async def check_budget_status(db: Session, budget_id: int, user_id: int) -> schemas.BudgetStatus:
    """Check budget status and calculate spending"""
    budget = crud.get_budget(db, budget_id, user_id)
    if not budget:
        return None
    
    # Get transactions from transaction service
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{TRANSACTION_SERVICE_URL}/api/transactions",
                params={
                    "transaction_type": "expense",
                    "category": budget.category,
                    "start_date": budget.start_date.isoformat(),
                    "end_date": budget.end_date.isoformat()
                },
                timeout=10.0
            )
            transactions = response.json() if response.status_code == 200 else []
    except Exception as e:
        logger.error(f"Error fetching transactions: {e}")
        transactions = []
    
    # Calculate spending
    spent = sum(t.get("amount", 0) for t in transactions)
    remaining = budget.amount - spent
    percentage_used = (spent / budget.amount * 100) if budget.amount > 0 else 0
    alert_triggered = percentage_used >= budget.alert_threshold
    
    return schemas.BudgetStatus(
        budget=budget,
        spent=round(spent, 2),
        remaining=round(remaining, 2),
        percentage_used=round(percentage_used, 2),
        alert_triggered=alert_triggered
    )