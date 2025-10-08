"""
Shared middleware for all microservices
"""
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
import jwt
import logging
import time
from typing import Optional

logger = logging.getLogger(__name__)

JWT_SECRET = "your-secret-key-change-in-production"
JWT_ALGORITHM = "HS256"


async def verify_token(request: Request) -> Optional[dict]:
    """Verify JWT token from Authorization header"""
    auth_header = request.headers.get("Authorization")
    
    if not auth_header:
        return None
    
    try:
        scheme, token = auth_header.split()
        if scheme.lower() != "bearer":
            return None
            
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except (ValueError, jwt.InvalidTokenError) as e:
        logger.warning(f"Token verification failed: {e}")
        return None


class AuthMiddleware:
    """Middleware to verify JWT tokens"""
    
    def __init__(self, app):
        self.app = app
    
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        
        request = Request(scope, receive)
        
        # Skip auth for health checks and docs
        if request.url.path in ["/health", "/docs", "/openapi.json", "/api/auth/login", "/api/auth/register"]:
            await self.app(scope, receive, send)
            return
        
        # Verify token
        payload = await verify_token(request)
        
        if not payload:
            response = JSONResponse(
                status_code=401,
                content={"detail": "Invalid or missing authentication token"}
            )
            await response(scope, receive, send)
            return
        
        # Add user info to request state
        scope["user_id"] = payload.get("user_id")
        scope["username"] = payload.get("username")
        
        await self.app(scope, receive, send)


class LoggingMiddleware:
    """Middleware to log requests"""
    
    def __init__(self, app):
        self.app = app
    
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        
        request = Request(scope, receive)
        start_time = time.time()
        
        await self.app(scope, receive, send)
        
        process_time = time.time() - start_time
        logger.info(
            f"{request.method} {request.url.path} "
            f"completed in {process_time:.3f}s"
        )


def get_current_user(request: Request) -> int:
    """Extract user_id from request state"""
    user_id = getattr(request.state, "user_id", None)
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user_id