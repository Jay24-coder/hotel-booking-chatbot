"""
OpenAI LLM provider implementation.

This module provides OpenAI-specific LLM initialization and configuration.
"""

from typing import Optional, Any
from langchain_openai import ChatOpenAI
from langchain_core.language_models import BaseChatModel
from app.integrations.llms.base import BaseLLMProvider
from app.core.config import get_settings


class OpenAIProvider(BaseLLMProvider):
    """
    OpenAI LLM provider implementation.
    
    Handles initialization and configuration of OpenAI chat models.
    """
    
    def __init__(self):
        """Initialize OpenAI provider with settings from config."""
        self.settings = get_settings()
    
    def get_model(
        self,
        model_name: Optional[str] = None,
        temperature: Optional[float] = None,
        api_key: Optional[str] = None,
        **kwargs: Any
    ) -> BaseChatModel:
        """
        Get an initialized OpenAI chat model instance.
        
        Args:
            model_name: Name of the OpenAI model (defaults to config setting)
            temperature: Temperature setting (defaults to config setting)
            api_key: OpenAI API key (defaults to config setting)
            **kwargs: Additional parameters passed to ChatOpenAI
            
        Returns:
            ChatOpenAI: An initialized OpenAI chat model instance
        """
        return ChatOpenAI(
            api_key=api_key or self.settings.openai_api_key,
            model=model_name or self.settings.openai_model,
            temperature=temperature if temperature is not None else self.settings.openai_temperature,
            **kwargs
        )
    
    def get_default_model(self) -> BaseChatModel:
        """
        Get the default configured OpenAI model instance.
        
        Returns:
            ChatOpenAI: The default OpenAI chat model instance
        """
        return self.get_model()


# Global provider instance
_openai_provider: Optional[OpenAIProvider] = None


def get_openai_provider() -> OpenAIProvider:
    """
    Get the global OpenAI provider instance.
    
    Returns:
        OpenAIProvider: The singleton OpenAI provider instance
    """
    global _openai_provider
    if _openai_provider is None:
        _openai_provider = OpenAIProvider()
    return _openai_provider


def get_openai_model(
    model_name: Optional[str] = None,
    temperature: Optional[float] = None,
    **kwargs: Any
) -> BaseChatModel:
    """
    Convenience function to get an OpenAI model instance.
    
    Args:
        model_name: Name of the OpenAI model (defaults to config setting)
        temperature: Temperature setting (defaults to config setting)
        **kwargs: Additional parameters passed to ChatOpenAI
        
    Returns:
        ChatOpenAI: An initialized OpenAI chat model instance
    """
    provider = get_openai_provider()
    return provider.get_model(model_name=model_name, temperature=temperature, **kwargs)
