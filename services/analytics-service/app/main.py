# analytics-service/app/main.py
"""Analytics Service - Spending trends and insights"""
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
import logging
from typing import Optional
from datetime import date

from . import schemas, analytics
from .cache import CacheManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Analytics Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

cache_manager = CacheManager()


@app.on_event("startup")
async def startup_event():
    await cache_manager.init()
    logger.info("Analytics service started")


@app.on_event("shutdown")
async def shutdown_event():
    await cache_manager.close()


def get_user_id(request: Request) -> int:
    user_id = getattr(request.state, "user_id", None)
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user_id


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "analytics-service"}


@app.get("/api/analytics/spending-by-category", response_model=schemas.CategoryAnalytics)
async def get_spending_by_category(
    request: Request,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
):
    """Get spending breakdown by category"""
    user_id = get_user_id(request)
    
    cache_key = f"analytics:category:{user_id}:{start_date}:{end_date}"
    cached = await cache_manager.get(cache_key)
    if cached:
        logger.info(f"Cache hit for category analytics")
        return cached
    
    data = await analytics.get_spending_by_category(user_id, start_date, end_date)
    await cache_manager.set(cache_key, data, expire=600)
    
    return data


@app.get("/api/analytics/trends", response_model=schemas.TrendAnalytics)
async def get_spending_trends(
    request: Request,
    period: str = "monthly",
    months: int = 6
):
    """Get spending trends over time"""
    user_id = get_user_id(request)
    
    cache_key = f"analytics:trends:{user_id}:{period}:{months}"
    cached = await cache_manager.get(cache_key)
    if cached:
        logger.info(f"Cache hit for trend analytics")
        return cached
    
    data = await analytics.get_spending_trends(user_id, period, months)
    await cache_manager.set(cache_key, data, expire=600)
    
    return data


@app.get("/api/analytics/summary", response_model=schemas.AnalyticsSummary)
async def get_analytics_summary(
    request: Request,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
):
    """Get comprehensive analytics summary"""
    user_id = get_user_id(request)
    
    cache_key = f"analytics:summary:{user_id}:{start_date}:{end_date}"
    cached = await cache_manager.get(cache_key)
    if cached:
        logger.info(f"Cache hit for analytics summary")
        return cached
    
    data = await analytics.get_analytics_summary(user_id, start_date, end_date)
    await cache_manager.set(cache_key, data, expire=600)
    
    return data