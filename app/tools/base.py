"""
Base tool interface for LangGraph tools.

This module provides base classes and interfaces for tool definitions.
Tools should be decorated with @tool from langchain_core.tools and return
appropriate types (Command, ToolMessage, etc.).
"""

from typing import Protocol, Any
from langchain_core.tools import BaseTool


class ToolProtocol(Protocol):
    """Protocol defining the interface for tools."""
    
    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        """Execute the tool with given arguments."""
        ...


# Base tool class can be extended if needed
class BaseToolInterface:
    """Base class for tool implementations."""
    pass
