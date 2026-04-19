"""
Custom exception classes for the application.

This module defines application-specific exceptions that provide
better error handling and debugging capabilities.
"""


class ApplicationError(Exception):
    """Base exception class for all application errors."""
    
    def __init__(self, message: str, details: dict = None):
        """
        Initialize application error.
        
        Args:
            message: Human-readable error message
            details: Optional dictionary with additional error details
        """
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ConfigurationError(ApplicationError):
    """Raised when there's a configuration-related error."""
    pass


class WorkflowError(ApplicationError):
    """Raised when there's an error in workflow execution."""
    pass


class AgentError(ApplicationError):
    """Raised when there's an error in agent execution."""
    pass


class ToolError(ApplicationError):
    """Raised when there's an error in tool execution."""
    pass


class MemoryError(ApplicationError):
    """Raised when there's an error in memory/state management."""
    pass


class IntegrationError(ApplicationError):
    """Raised when there's an error in external integration."""
    pass


class ChatwootError(IntegrationError):
    """Raised when there's an error communicating with Chatwoot API."""
    pass


class LLMError(IntegrationError):
    """Raised when there's an error with LLM provider."""
    pass


class DatabaseError(IntegrationError):
    """Raised when there's an error with database operations."""
    pass


class ValidationError(ApplicationError):
    """Raised when input validation fails."""
    pass


class PromptLoadError(ApplicationError):
    """Raised when there's an error loading prompts."""
    pass

class BookingAlreadyCancelledError(ValidationError):
    """Raised when a booking is already cancelled."""
    pass


class BookingAPIError(IntegrationError):
    """Raised when the booking API returns an unexpected error."""
    pass