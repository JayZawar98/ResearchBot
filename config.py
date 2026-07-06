import os
from typing import Optional
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

# Load environment variables from .env file if present
load_dotenv()

class Settings(BaseSettings):
    # Core settings
    AGENT_ENABLED: bool = True
    STARTER_DOMAIN: str = "Creator economy / content monetization"
    RUN_INTERVAL_HOURS: int = 1

    # Confidence thresholds
    CONFIDENCE_SEND_THRESHOLD: int = 70
    CONFIDENCE_REVIEW_THRESHOLD: int = 40

    # LLM Configuration
    LLM_PROVIDER: str = "groq" # groq | anthropic | openai | gemini
    LLM_MODEL: str = "llama-3.3-70b-versatile"
    MAX_TOKENS_PER_RUN: int = 50000

    # API Keys
    GROQ_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None

    # Telegram Delivery
    TELEGRAM_BOT_TOKEN: Optional[str] = None
    TELEGRAM_REPORT_CHAT_ID: Optional[str] = None
    TELEGRAM_ALERT_CHAT_ID: Optional[str] = None

    # Collectors - API Keys
    REDDIT_CLIENT_ID: Optional[str] = None
    REDDIT_CLIENT_SECRET: Optional[str] = None
    REDDIT_USER_AGENT: str = "windows:opportunity-agent:v1.0 (by /u/YOUR_USERNAME)"

    PRODUCTHUNT_TOKEN: Optional[str] = None
    NEWSAPI_KEY: Optional[str] = None
    FRED_API_KEY: Optional[str] = None
    YOUTUBE_API_KEY: Optional[str] = None
    SERPER_API_KEY: Optional[str] = None
    
    # DB path
    DATABASE_URL: str = "sqlite:///./storage.db"

    class Config:
        env_file = ".env"
        extra = "ignore"

# Instantiate settings
settings = Settings()
