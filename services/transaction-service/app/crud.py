"""
CRUD operations for Transaction Service
"""
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import date
from . import models, schemas


def create_transaction(db: Session, transaction: schemas.TransactionCreate, user_id: int):
    """Create a new transaction"""
    db_transaction = models.Transaction(
        user_id=user_id,
        type=transaction.type,
        amount=transaction.amount,
        category=transaction.category,
        description=transaction.description,
        date=transaction.date
    )
    db.add(db_transaction)
    db.commit()
    db.refresh(db_transaction)
    return db_transaction


def get_transactions(
    db: Session,
    user_id: int,
    skip: int = 0,
    limit: int = 100,
    transaction_type: Optional[str] = None,
    category: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
) -> List[models.Transaction]:
    """Get transactions with filters"""
    query = db.query(models.Transaction).filter(models.Transaction.user_id == user_id)
    
    if transaction_type:
        query = query.filter(models.Transaction.type == transaction_type)
    
    if category:
        query = query.filter(models.Transaction.category == category.lower())
    
    if start_date:
        query = query.filter(models.Transaction.date >= start_date)
    
    if end_date:
        query = query.filter(models.Transaction.date <= end_date)
    
    return query.order_by(models.Transaction.date.desc()).offset(skip).limit(limit).all()


def get_transaction(db: Session, transaction_id: int, user_id: int):
    """Get a specific transaction"""
    return db.query(models.Transaction).filter(
        models.Transaction.id == transaction_id,
        models.Transaction.user_id == user_id
    ).first()


def update_transaction(
    db: Session,
    transaction_id: int,
    user_id: int,
    transaction_update: schemas.TransactionUpdate
):
    """Update a transaction"""
    db_transaction = get_transaction(db, transaction_id, user_id)
    
    if not db_transaction:
        return None
    
    update_data = transaction_update.model_dump(exclude_unset=True)
    
    for key, value in update_data.items():
        setattr(db_transaction, key, value)
    
    db.commit()
    db.refresh(db_transaction)
    return db_transaction


def delete_transaction(db: Session, transaction_id: int, user_id: int) -> bool:
    """Delete a transaction"""
    db_transaction = get_transaction(db, transaction_id, user_id)
    
    if not db_transaction:
        return False
    
    db.delete(db_transaction)
    db.commit()
    return True


def get_transaction_summary(
    db: Session,
    user_id: int,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
) -> schemas.TransactionSummary:
    """Get transaction summary"""
    query = db.query(models.Transaction).filter(models.Transaction.user_id == user_id)
    
    if start_date:
        query = query.filter(models.Transaction.date >= start_date)
    
    if end_date:
        query = query.filter(models.Transaction.date <= end_date)
    
    # Calculate totals
    income_total = query.filter(
        models.Transaction.type == models.TransactionType.INCOME
    ).with_entities(func.sum(models.Transaction.amount)).scalar() or 0.0
    
    expense_total = query.filter(
        models.Transaction.type == models.TransactionType.EXPENSE
    ).with_entities(func.sum(models.Transaction.amount)).scalar() or 0.0
    
    transaction_count = query.count()
    
    return schemas.TransactionSummary(
        total_income=round(income_total, 2),
        total_expense=round(expense_total, 2),
        balance=round(income_total - expense_total, 2),
        transaction_count=transaction_count
    )