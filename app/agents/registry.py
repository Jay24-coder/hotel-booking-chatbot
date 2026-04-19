"""
Agent registry for managing agent instances.

This module provides a registry pattern for registering and retrieving
agent implementations, supporting both class-based and function-based agents.
"""

from typing import Dict, Callable, Optional, Any
from app.agents.base import BaseAgent
from app.memory.state import State
from loguru import logger


class AgentRegistry:
    """
    Registry for managing agent instances.
    
    Supports both class-based agents (inheriting from BaseAgent) and
    function-based agents (for backward compatibility).
    """
    
    def __init__(self):
        """Initialize an empty registry."""
        self._agents: Dict[str, Any] = {}
        self._node_functions: Dict[str, Callable[[State], State]] = {}
        self._router_functions: Dict[str, Callable[[State], Any]] = {}
        self._tool_nodes: Dict[str, Optional[Callable]] = {}
    
    def register_agent(
        self,
        name: str,
        node_function: Callable[[State], State],
        router_function: Callable[[State], Any],
        tool_node: Optional[Callable] = None,
    ) -> None:
        """
        Register a function-based agent.
        
        Args:
            name: Unique identifier for the agent
            node_function: Function that processes state (agent node)
            router_function: Function that routes to next node
            tool_node: Optional tool node function
            
        Example:
            registry.register_agent(
                name="product",
                node_function=product_recommendation,
                router_function=product_recommendation_router,
                tool_node=product_recommendation_tool_node,
            )
        """
        if name in self._agents:
            logger.warning("Agent '{}' already registered, overwriting", name)
        
        self._agents[name] = {
            "type": "function",
            "node": node_function,
            "router": router_function,
            "tool_node": tool_node,
        }
        self._node_functions[name] = node_function
        self._router_functions[name] = router_function
        if tool_node is not None:
            self._tool_nodes[name] = tool_node
        
        logger.debug("Registered function-based agent: {}", name)
    
    def register_class_agent(self, agent: BaseAgent) -> None:
        """
        Register a class-based agent (inheriting from BaseAgent).
        
        Args:
            agent: Agent instance to register
            
        Example:
            registry.register_class_agent(ProductAgent(name="product"))
        """
        name = agent.get_name()
        if name in self._agents:
            logger.warning("Agent '{}' already registered, overwriting", name)
        
        self._agents[name] = {
            "type": "class",
            "instance": agent,
        }
        self._node_functions[name] = agent.process
        self._router_functions[name] = agent.route
        tool_node = agent.get_tool_node()
        if tool_node is not None:
            self._tool_nodes[name] = tool_node
        
        logger.debug("Registered class-based agent: {}", name)
    
    def get_node_function(self, name: str) -> Optional[Callable[[State], State]]:
        """
        Get the node function for an agent.
        
        Args:
            name: Agent name
            
        Returns:
            Node function or None if not found
        """
        return self._node_functions.get(name)
    
    def get_router_function(self, name: str) -> Optional[Callable[[State], Any]]:
        """
        Get the router function for an agent.
        
        Args:
            name: Agent name
            
        Returns:
            Router function or None if not found
        """
        return self._router_functions.get(name)
    
    def get_tool_node(self, name: str) -> Optional[Callable]:
        """
        Get the tool node for an agent.
        
        Args:
            name: Agent name
            
        Returns:
            Tool node function or None if not found or not applicable
        """
        return self._tool_nodes.get(name)
    
    def get_agent(self, name: str) -> Optional[Any]:
        """
        Get the full agent instance or configuration.
        
        Args:
            name: Agent name
            
        Returns:
            Agent instance (for class-based) or configuration dict (for function-based)
        """
        return self._agents.get(name)
    
    def list_agents(self) -> list[str]:
        """
        List all registered agent names.
        
        Returns:
            List of agent names
        """
        return list(self._agents.keys())
    
    def is_registered(self, name: str) -> bool:
        """
        Check if an agent is registered.
        
        Args:
            name: Agent name
            
        Returns:
            True if agent is registered, False otherwise
        """
        return name in self._agents
    
    def unregister(self, name: str) -> bool:
        """
        Unregister an agent.
        
        Args:
            name: Agent name
            
        Returns:
            True if agent was removed, False if not found
        """
        if name not in self._agents:
            return False
        
        del self._agents[name]
        self._node_functions.pop(name, None)
        self._router_functions.pop(name, None)
        self._tool_nodes.pop(name, None)
        
        logger.debug("Unregistered agent: {}", name)
        return True


# Global registry instance
_registry: Optional[AgentRegistry] = None


def get_registry() -> AgentRegistry:
    """
    Get the global agent registry instance.
    
    Returns:
        AgentRegistry: The singleton registry instance
    """
    global _registry
    if _registry is None:
        _registry = AgentRegistry()
    return _registry
