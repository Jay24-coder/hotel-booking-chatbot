"""
Agent-related routes.
Placeholder for future agent management endpoints.
"""
from fastapi import APIRouter

router = APIRouter()


@router.get("/agents")
async def list_agents():
    """
    List available agents.
    
    Returns:
        dict: List of available agents
    """
    # Placeholder implementation
    return {
        "agents": [],
        "message": "Agent listing endpoint - to be implemented",
    }
