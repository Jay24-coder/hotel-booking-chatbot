"""
Base agent interface and abstract base class.

This module defines the abstract base class for agent implementations,
ensuring a consistent interface across different agent types.
"""

from abc import ABC, abstractmethod
from typing import Any, Callable, Optional
from app.memory.state import State


class BaseAgent(ABC):
    """
    Abstract base class for agent implementations.
    
    This class defines the interface that all agent implementations
    should follow, ensuring consistency and allowing for easy agent management.
    
    Agents can be implemented as classes inheriting from BaseAgent, or
    as standalone functions (for backward compatibility).
    """
    
    def __init__(self, name: str):
        """
        Initialize the agent.
        
        Args:
            name: Unique identifier for this agent
        """
        self.name = name
    
    @abstractmethod
    def process(self, state: State) -> State:
        """
        Process the agent's main logic.
        
        This is the primary node function that processes state and returns
        updated state.
        
        Args:
            state: Current conversation state
            
        Returns:
            Updated state after agent processing
            
        Raises:
            NotImplementedError: Must be implemented by subclasses
        """
        raise NotImplementedError("Subclasses must implement process")
    
    @abstractmethod
    def route(self, state: State) -> Any:
        """
        Route to the next node in the graph.
        
        This is the router function that determines the next step in the workflow.
        
        Args:
            state: Current conversation state
            
        Returns:
            Next node name or END
            
        Raises:
            NotImplementedError: Must be implemented by subclasses
        """
        raise NotImplementedError("Subclasses must implement route")
    
    def get_tool_node(self) -> Optional[Callable]:
        """
        Get the tool node for this agent, if applicable.
        
        Returns:
            Tool node function or None if agent doesn't use tools
            
        Note:
            This is optional - not all agents need tool nodes.
            Default implementation returns None.
        """
        return None
    
    def get_name(self) -> str:
        """
        Get the agent's name.
        
        Returns:
            Agent name
        """
        return self.name
