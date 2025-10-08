# budget-service/app/crud.py
"""CRUD operations for Budget Service"""
from sqlalchemy.orm import Session
from typing import List
from . import models, schemas


def create_budget(db: Session, budget: schemas.BudgetCreate, user_id: int):
    db_budget = models.Budget(
        user_id=user_id,
        category=budget.category.lower(),
        amount=budget.amount,
        period=budget.period,
        start_date=budget.start_date,
        end_date=budget.end_date,
        alert_threshold=budget.alert_threshold
    )
    db.add(db_budget)
    db.commit()
    db.refresh(db_budget)
    return db_budget


def get_budgets(db: Session, user_id: int) -> List[models.Budget]:
    return db.query(models.Budget).filter(models.Budget.user_id == user_id).all()


def get_budget(db: Session, budget_id: int, user_id: int):
    return db.query(models.Budget).filter(
        models.Budget.id == budget_id,
        models.Budget.user_id == user_id
    ).first()


def update_budget(db: Session, budget_id: int, user_id: int, budget_update: schemas.BudgetUpdate):
    db_budget = get_budget(db, budget_id, user_id)
    if not db_budget:
        return None
    
    update_data = budget_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_budget, key, value)
    
    db.commit()
    db.refresh(db_budget)
    return db_budget


def delete_budget(db: Session, budget_id: int, user_id: int) -> bool:
    db_budget = get_budget(db, budget_id, user_id)
    if not db_budget:
        return False
    db.delete(db_budget)
    db.commit()
    return True