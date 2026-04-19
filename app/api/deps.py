"""
Dependency injection for API routes.
Provides shared dependencies like service instances.
"""
from app.services.chat_service import ChatService

# Shared service instances
_chat_service: ChatService | None = None


def get_chat_service() -> ChatService:
    """
    Get or create ChatService instance.
    Uses singleton pattern to ensure single instance across requests.
    
    Returns:
        ChatService: ChatService instance
    """
    global _chat_service
    if _chat_service is None:
        _chat_service = ChatService()
    return _chat_service
