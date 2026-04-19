"""
Tool registry for managing and accessing tool instances.

This module provides a centralized registry for all tools used in the application.
"""

from typing import Dict, Any
from langchain_core.tools import BaseTool


class ToolRegistry:
    """Registry for managing tool instances."""
    
    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}
    
    def register(self, name: str, tool: BaseTool) -> None:
        """Register a tool with the registry.
        
        Args:
            name: Name identifier for the tool
            tool: Tool instance to register
        """
        self._tools[name] = tool
    
    def get(self, name: str) -> BaseTool:
        """Get a tool by name.
        
        Args:
            name: Name identifier for the tool
            
        Returns:
            Tool instance
            
        Raises:
            KeyError: If tool is not found
        """
        if name not in self._tools:
            raise KeyError(f"Tool '{name}' not found in registry")
        return self._tools[name]
    
    def get_all(self) -> Dict[str, BaseTool]:
        """Get all registered tools.
        
        Returns:
            Dictionary of all registered tools
        """
        return self._tools.copy()
    
    def list_tools(self) -> list[str]:
        """List all registered tool names.
        
        Returns:
            List of tool names
        """
        return list(self._tools.keys())


# Global registry instance
_registry = ToolRegistry()


def get_registry() -> ToolRegistry:
    """Get the global tool registry instance.
    
    Returns:
        Global ToolRegistry instance
    """
    return _registry
