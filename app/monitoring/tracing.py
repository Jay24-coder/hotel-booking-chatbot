"""
Tracing and observability module for Langfuse integration.
Extracted from chat_service.py to centralize observability code.
"""
from langfuse.langchain import CallbackHandler
from loguru import logger


def get_langfuse_handler() -> CallbackHandler:
    """
    Create and return a Langfuse CallbackHandler for tracing.

    Returns:
        CallbackHandler: Langfuse callback handler instance for LangChain tracing.
    """
    try:
        handler = CallbackHandler()
        logger.debug("Langfuse CallbackHandler created successfully")
        return handler
    except Exception as exc:
        logger.warning("Failed to create Langfuse handler: {}", exc)
        # Return a handler anyway - Langfuse will handle missing credentials gracefully
        return CallbackHandler()
