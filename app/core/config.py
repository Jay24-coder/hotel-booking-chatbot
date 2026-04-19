"""
Configuration management module.

Centralizes environment variable loading and configuration settings.
This module provides a single source of truth for application configuration.
"""

import os
from typing import Optional
from dotenv import load_dotenv


# Load environment variables from .env file
load_dotenv()


class Settings:
    """Application settings loaded from environment variables."""
    
    def __init__(self):
        """Initialize settings from environment variables."""
        # OpenAI Configuration
        self.openai_api_key: Optional[str] = os.getenv("OPENAI_API_KEY_FOCALWORKS")
        self.openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
        self.openai_temperature: float = float(os.getenv("OPENAI_TEMPERATURE", "0.3"))
        
        # Chatwoot Configuration
        self.chatwoot_api_base_url: Optional[str] = os.getenv("CHATWOOT_API_BASE_URL")
        
        # Database Configuration
        self.postgres_db_uri: Optional[str] = os.getenv("POSTGRES_DB_URI")
        
        # Feature Flags
        use_gifting = os.getenv("USE_GIFTING_RESPONSE", "false").lower()
        self.use_gifting_response: bool = use_gifting == "true"
        
        # Service Provider Configuration
        self.service_provider: Optional[str] = os.getenv("SERVICE_PROVIDER")
            
    def reload(self) -> None:
        """
        Reload settings from environment variables.
        
        Note:
            Useful for testing or when environment variables change at runtime.
        """
        # Reload dotenv
        load_dotenv(override=True)
        
        # Reinitialize all settings
        self.__init__()


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """
    Get the global settings instance.
    
    Returns:
        Settings: The application settings instance
        
    Note:
        This function creates a singleton instance on first call.
    """
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reload_settings() -> Settings:
    """
    Reload settings from environment variables.
    
    Returns:
        Settings: A new settings instance with reloaded values
        
    Note:
        Useful for testing or when environment variables change at runtime.
    """
    global _settings
    _settings = Settings()
    return _settings


# Convenience function for backward compatibility
def get_env(key: str, default: Optional[str] = None) -> Optional[str]:
    """
    Get environment variable value.
    
    Args:
        key: Environment variable name
        default: Default value if key is not found
        
    Returns:
        Environment variable value or default
        
    Note:
        This is a convenience wrapper around os.getenv for backward compatibility.
        Prefer using get_settings() for type-safe configuration access.
    """
    return os.getenv(key, default)

