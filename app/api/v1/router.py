"""
API v1 router - aggregates all v1 routes.
"""
from fastapi import APIRouter

from app.api.v1.routes import chat, health, agents

# Create main router for v1 API
router = APIRouter(prefix="/api/v1", tags=["v1"])

# Include route modules
router.include_router(chat.router, prefix="/chat", tags=["chat"])
router.include_router(health.router, tags=["health"])
router.include_router(agents.router, prefix="/agents", tags=["agents"])
