# config.py
import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration with environment variable support."""
    
    # Required
    telegram_token: str
    
    # Optional with defaults
    apify_token: Optional[str] = None
    database_url: str = "sqlite:///bot.db"
    
    # Cache settings
    cache_ttl_seconds: int = 21600  # 6 hours
    cache_max_states: int = 20
    cache_max_listings_per_key: int = 30
    
    # Rate limiting
    listings_per_batch: int = 20
    send_delay_seconds: float = 0.6
    fetch_delay_seconds: float = 1.2
    
    # Scheduling
    weekly_alert_hour: int = 8  # 8 AM UTC
    weekly_alert_day: int = 0  # Monday
    test_alert_delay: int = 10  # seconds after startup
    
    # Limits
    max_subscriptions_per_user: int = 5
    max_price: int = 50_000_000
    max_results_per_query: int = 50
    
    # Logging
    log_level: str = "INFO"
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


# Singleton instance
settings = Settings()
