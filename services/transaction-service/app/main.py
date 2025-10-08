"""
Transaction Service - Expense and income tracking
"""
from fastapi import FastAPI, Depends, HTTPException, status, Header
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional
import logging
from datetime import date
import jwt
import os

from . import models, schemas, crud
from .database import engine, get_db
from .cache import CacheManager
from .config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# JWT Configuration - Read from environment or use default
SECRET_KEY = os.getenv("SECRET_KEY", "1zKRVLlhhKcMe0hWGSRZHjnmHLY5XKShzeASAjaYWz4")
ALGORITHM = "HS256"

# Create database tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Transaction Service",
    description="Transaction management microservice for expenses and income",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize cache
cache_manager = CacheManager()


@app.on_event("startup")
async def startup_event():
    """Initialize cache on startup"""
    await cache_manager.init()
    logger.info("Transaction service started")


@app.on_event("shutdown")
async def shutdown_event():
    """Close cache connection on shutdown"""
    await cache_manager.close()
    logger.info("Transaction service shutdown")


def get_current_user(authorization: str = Header(None)) -> int:
    """Extract user_id from JWT token"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise HTTPException(status_code=401, detail="Invalid authentication scheme")
        
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("user_id")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        return user_id
    except (ValueError, jwt.InvalidTokenError) as e:
        logger.warning(f"Token verification failed: {e}")
        raise HTTPException(status_code=401, detail="Invalid token")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "transaction-service"}


@app.post("/api/transactions", response_model=schemas.TransactionResponse, status_code=status.HTTP_201_CREATED)
async def create_transaction(
    transaction: schemas.TransactionCreate,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new transaction"""
    new_transaction = crud.create_transaction(db, transaction, user_id)
    
    # Invalidate cache
    await cache_manager.delete(f"transactions:{user_id}")
    await cache_manager.delete(f"transactions:{user_id}:summary")
    
    logger.info(f"Transaction created: {new_transaction.id} for user {user_id}")
    
    return new_transaction


@app.get("/api/transactions", response_model=List[schemas.TransactionResponse])
async def get_transactions(
    user_id: int = Depends(get_current_user),
    skip: int = 0,
    limit: int = 100,
    transaction_type: Optional[str] = None,
    category: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db)
):
    """Get user transactions with optional filters"""
    cache_key = f"transactions:{user_id}:{skip}:{limit}:{transaction_type}:{category}:{start_date}:{end_date}"
    
    # Try to get from cache
    cached = await cache_manager.get(cache_key)
    if cached:
        logger.info(f"Cache hit for user {user_id} transactions")
        return cached
    
    # Get from database
    transactions = crud.get_transactions(
        db,
        user_id=user_id,
        skip=skip,
        limit=limit,
        transaction_type=transaction_type,
        category=category,
        start_date=start_date,
        end_date=end_date
    )
    
    # Cache results
    await cache_manager.set(cache_key, [t.__dict__ for t in transactions], expire=300)
    
    logger.info(f"Retrieved {len(transactions)} transactions for user {user_id}")
    
    return transactions


@app.get("/api/transactions/{transaction_id}", response_model=schemas.TransactionResponse)
async def get_transaction(
    transaction_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific transaction by ID"""
    transaction = crud.get_transaction(db, transaction_id, user_id)
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    return transaction


@app.put("/api/transactions/{transaction_id}", response_model=schemas.TransactionResponse)
async def update_transaction(
    transaction_id: int,
    transaction_update: schemas.TransactionUpdate,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update an existing transaction"""
    transaction = crud.update_transaction(db, transaction_id, user_id, transaction_update)
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    # Invalidate cache
    await cache_manager.delete(f"transactions:{user_id}")
    await cache_manager.delete(f"transactions:{user_id}:summary")
    
    logger.info(f"Transaction updated: {transaction_id} for user {user_id}")
    
    return transaction


@app.delete("/api/transactions/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_transaction(
    transaction_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a transaction"""
    success = crud.delete_transaction(db, transaction_id, user_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    # Invalidate cache
    await cache_manager.delete(f"transactions:{user_id}")
    await cache_manager.delete(f"transactions:{user_id}:summary")
    
    logger.info(f"Transaction deleted: {transaction_id} for user {user_id}")
    
    return None


@app.get("/api/transactions/summary/all", response_model=schemas.TransactionSummary)
async def get_transaction_summary(
    user_id: int = Depends(get_current_user),
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db)
):
    """Get transaction summary"""
    cache_key = f"transactions:{user_id}:summary:{start_date}:{end_date}"
    
    # Try to get from cache
    cached = await cache_manager.get(cache_key)
    if cached:
        logger.info(f"Cache hit for user {user_id} summary")
        return cached
    
    # Calculate summary
    summary = crud.get_transaction_summary(db, user_id, start_date, end_date)
    
    # Cache results
    await cache_manager.set(cache_key, summary, expire=600)
    
    logger.info(f"Calculated summary for user {user_id}")
    
    return summary


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
