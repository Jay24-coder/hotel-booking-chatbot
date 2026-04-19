"""
Application lifecycle management module.

This module provides hooks for application startup and shutdown,
allowing for proper resource initialization and cleanup.
"""

from typing import Callable, List, Optional
from contextlib import asynccontextmanager
from loguru import logger
from fastapi import FastAPI


# Global lifecycle hooks
_startup_hooks: List[Callable[[], None]] = []
_shutdown_hooks: List[Callable[[], None]] = []


def register_startup_hook(func: Callable[[], None]) -> None:
    """
    Register a function to be called during application startup.
    
    Args:
        func: Function to call during startup (should be synchronous)
        
    Example:
        @register_startup_hook
        def initialize_database():
            # Initialize database connection
            pass
    """
    _startup_hooks.append(func)
    logger.debug("Registered startup hook: {}", func.__name__)


def register_shutdown_hook(func: Callable[[], None]) -> None:
    """
    Register a function to be called during application shutdown.
    
    Args:
        func: Function to call during shutdown (should be synchronous)
        
    Example:
        @register_shutdown_hook
        def cleanup_resources():
            # Cleanup resources
            pass
    """
    _shutdown_hooks.append(func)
    logger.debug("Registered shutdown hook: {}", func.__name__)


def execute_startup_hooks() -> None:
    """
    Execute all registered startup hooks.
    
    This function should be called during application startup.
    Hooks are executed in the order they were registered.
    """
    logger.info("Executing {} startup hooks", len(_startup_hooks))
    for hook in _startup_hooks:
        try:
            logger.debug("Executing startup hook: {}", hook.__name__)
            hook()
        except Exception as e:
            logger.exception("Startup hook '{}' failed: {}", hook.__name__, e)
            raise


def execute_shutdown_hooks() -> None:
    """
    Execute all registered shutdown hooks.
    
    This function should be called during application shutdown.
    Hooks are executed in reverse order of registration.
    """
    logger.info("Executing {} shutdown hooks", len(_shutdown_hooks))
    for hook in reversed(_shutdown_hooks):
        try:
            logger.debug("Executing shutdown hook: {}", hook.__name__)
            hook()
        except Exception as e:
            logger.exception("Shutdown hook '{}' failed: {}", hook.__name__, e)
            # Don't raise - continue with other shutdown hooks


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI lifespan context manager for application lifecycle.
    
    This function can be used as the lifespan parameter in FastAPI app initialization:
    
    Example:
        app = FastAPI(lifespan=lifespan)
    
    Args:
        app: FastAPI application instance
    """
    # Startup
    logger.info("Application startup")
    try:
        execute_startup_hooks()
        logger.info("Application startup completed")
    except Exception as e:
        logger.exception("Application startup failed: {}", e)
        raise
    
    yield
    
    # Shutdown
    logger.info("Application shutdown")
    try:
        execute_shutdown_hooks()
        logger.info("Application shutdown completed")
    except Exception as e:
        logger.exception("Application shutdown failed: {}", e)


def clear_hooks() -> None:
    """
    Clear all registered hooks.
    
    This is primarily useful for testing.
    """
    global _startup_hooks, _shutdown_hooks
    _startup_hooks.clear()
    _shutdown_hooks.clear()
    logger.debug("Cleared all lifecycle hooks")

