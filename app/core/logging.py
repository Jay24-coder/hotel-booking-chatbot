"""
Centralized logging configuration for the application.
This module should be imported first before any other app modules that use logging.
"""
from pathlib import Path
from loguru import logger
import os


def setup_logging():
    """
    Configure loguru logger to save logs to the logs folder.
    This should be called once at application startup.
    """
    # Determine logs directory - works both locally and in Docker
    # Try to get from environment variable first (for Docker), otherwise use relative path
    logs_dir_env = os.getenv("LOGS_DIR")
    if logs_dir_env:
        logs_dir = Path(logs_dir_env)
    else:
        # Calculate relative to project root (2 levels up from this file: app/core/logging.py)
        logs_dir = Path(__file__).parent.parent.parent / "logs"
    
    logs_dir.mkdir(exist_ok=True)
    
    # Remove default handler
    logger.remove()
    
    # Add file handler with rotation
    logger.add(
        logs_dir / "app_{time:YYYY-MM-DD}.log",
        rotation="00:00",  # Rotate at midnight
        retention="30 days",  # Keep logs for 30 days
        compression="zip",  # Compress old logs
        level="DEBUG",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}",
        enqueue=True,  # Thread-safe logging
    )
    
    # Also keep console output for INFO and above with colors
    logger.add(
        lambda msg: print(msg, end=""),
        level="INFO",
        format="<cyan>{time:YYYY-MM-DD HH:mm:ss}</cyan> | <level>{level}</level> | <green>{name}</green>:<yellow>{line}</yellow> | {message}",
        colorize=True,  # Enable color output
    )
    
    logger.info("Logging configured. Logs will be saved to: {}", logs_dir)


# Auto-configure when module is imported
setup_logging()

