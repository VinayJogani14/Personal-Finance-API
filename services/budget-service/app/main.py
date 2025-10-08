# budget-service/app/main.py
"""Budget Service - Budget management and spending alerts"""
from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List
import logging

from . import models, schemas, crud, alerts
from .database import engine, get_db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Budget Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_user_id(request: Request) -> int:
    user_id = getattr(request.state, "user_id", None)
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user_id


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "budget-service"}


@app.post("/api/budgets", response_model=schemas.BudgetResponse, status_code=status.HTTP_201_CREATED)
async def create_budget(
    budget: schemas.BudgetCreate,
    request: Request,
    db: Session = Depends(get_db)
):
    """Create a new budget"""
    user_id = get_user_id(request)
    new_budget = crud.create_budget(db, budget, user_id)
    logger.info(f"Budget created: {new_budget.id} for user {user_id}")
    return new_budget


@app.get("/api/budgets", response_model=List[schemas.BudgetResponse])
async def get_budgets(request: Request, db: Session = Depends(get_db)):
    """Get all budgets for user"""
    user_id = get_user_id(request)
    return crud.get_budgets(db, user_id)


@app.get("/api/budgets/{budget_id}", response_model=schemas.BudgetResponse)
async def get_budget(budget_id: int, request: Request, db: Session = Depends(get_db)):
    """Get specific budget"""
    user_id = get_user_id(request)
    budget = crud.get_budget(db, budget_id, user_id)
    if not budget:
        raise HTTPException(status_code=404, detail="Budget not found")
    return budget


@app.put("/api/budgets/{budget_id}", response_model=schemas.BudgetResponse)
async def update_budget(
    budget_id: int,
    budget_update: schemas.BudgetUpdate,
    request: Request,
    db: Session = Depends(get_db)
):
    """Update a budget"""
    user_id = get_user_id(request)
    budget = crud.update_budget(db, budget_id, user_id, budget_update)
    if not budget:
        raise HTTPException(status_code=404, detail="Budget not found")
    return budget


@app.delete("/api/budgets/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_budget(budget_id: int, request: Request, db: Session = Depends(get_db)):
    """Delete a budget"""
    user_id = get_user_id(request)
    success = crud.delete_budget(db, budget_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Budget not found")
    return None


@app.get("/api/budgets/{budget_id}/status", response_model=schemas.BudgetStatus)
async def get_budget_status(
    budget_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """Get budget status with spending information"""
    user_id = get_user_id(request)
    status_info = await alerts.check_budget_status(db, budget_id, user_id)
    if not status_info:
        raise HTTPException(status_code=404, detail="Budget not found")
    return status_info