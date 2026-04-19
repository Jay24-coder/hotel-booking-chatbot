"""
Base LLM provider interface.

This module defines the abstract base class for LLM providers,
ensuring a consistent interface across different LLM implementations.
"""

from abc import ABC, abstractmethod
from typing import Any, Optional
from langchain_core.language_models import BaseChatModel


class BaseLLMProvider(ABC):
    """
    Abstract base class for LLM providers.
    
    This class defines the interface that all LLM provider implementations
    must follow, ensuring consistency and allowing for easy provider switching.
    """
    
    @abstractmethod
    def get_model(
        self,
        model_name: Optional[str] = None,
        temperature: Optional[float] = None,
        **kwargs: Any
    ) -> BaseChatModel:
        """
        Get an initialized LLM model instance.
        
        Args:
            model_name: Name of the model to use (provider-specific)
            temperature: Temperature setting for the model
            **kwargs: Additional provider-specific parameters
            
        Returns:
            BaseChatModel: An initialized chat model instance
            
        Raises:
            NotImplementedError: Must be implemented by subclasses
        """
        raise NotImplementedError("Subclasses must implement get_model")
    
    @abstractmethod
    def get_default_model(self) -> BaseChatModel:
        """
        Get the default configured LLM model instance.
        
        Returns:
            BaseChatModel: The default chat model instance
            
        Raises:
            NotImplementedError: Must be implemented by subclasses
        """
        raise NotImplementedError("Subclasses must implement get_default_model")
