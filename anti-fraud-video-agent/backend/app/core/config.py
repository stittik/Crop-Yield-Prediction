"""
Configuration management using Pydantic Settings
Loads from environment variables with sensible defaults
"""

from pydantic_settings import BaseSettings
from typing import List, Optional
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "production"
    
    # API
    API_V1_PREFIX: str = "/api/v1"
    PROJECT_NAME: str = "Anti-Fraud Video Agent"
    
    # Security
    SECRET_KEY: str = "change-this-in-production-use-openssl-rand-hex-32"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:3001",
        "https://admin.yourbank.com",
    ]
    
    # Database
    DATABASE_URL: str = "postgresql://antifraud:antifraud123@localhost:5432/antifraud"
    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "antifraud_audit"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_CACHE_TTL: int = 3600
    
    # HashiCorp Vault
    VAULT_ADDR: str = "http://localhost:8200"
    VAULT_TOKEN: str = "dev-token"
    VAULT_SECRET_PATH: str = "secret/antifraud"
    
    # Video Call Infrastructure
    DAILY_API_KEY: Optional[str] = None
    DAILY_DOMAIN: str = "yourbank.daily.co"
    AGORA_APP_ID: Optional[str] = None
    AGORA_APP_CERTIFICATE: Optional[str] = None
    VIDEO_CALL_DURATION_SECONDS: int = 25
    
    # Speech-to-Text
    DEEPGRAM_API_KEY: Optional[str] = None
    ASSEMBLYAI_API_KEY: Optional[str] = None
    STT_PROVIDER: str = "deepgram"  # deepgram or assemblyai
    
    # LLM Configuration
    LLM_PROVIDER: str = "openai"  # openai (grok), anthropic (claude), google (gemini)
    OPENAI_API_KEY: Optional[str] = None  # For Grok via OpenAI-compatible API
    ANTHROPIC_API_KEY: Optional[str] = None
    GOOGLE_API_KEY: Optional[str] = None
    LLM_MODEL: str = "gpt-4-turbo-preview"  # or claude-4, gemini-2.5-pro
    LLM_TEMPERATURE: float = 0.3
    LLM_MAX_TOKENS: int = 1000
    
    # Biometrics (Mock/SDK Configuration)
    IPROOF_API_KEY: Optional[str] = None
    IPROOF_SECRET: Optional[str] = None
    PINDROP_API_KEY: Optional[str] = None
    PHONEXIA_API_KEY: Optional[str] = None
    VOICE_BIOMETRICS_PROVIDER: str = "mock"  # mock, pindrop, phonexia
    LIVENESS_PROVIDER: str = "mock"  # mock, iproof, idlive
    
    # Agent Configuration
    AGENT_TIMEOUT_SECONDS: int = 20
    AGENT_PARALLEL_EXECUTION: bool = True
    CONFIDENCE_THRESHOLD: float = 0.95
    LIVENESS_THRESHOLD: float = 0.90
    FACE_MATCH_THRESHOLD: float = 0.85
    VOICE_MATCH_THRESHOLD: float = 0.80
    
    # Transaction Thresholds
    MIN_VERIFICATION_AMOUNT_INR: int = 50000
    MAX_TRANSACTION_AMOUNT_INR: int = 10000000
    
    # Secret Questions
    SECRET_QUESTIONS_COUNT: int = 300
    QUESTIONS_PER_VERIFICATION: int = 1
    
    # Monitoring
    LANGSMITH_API_KEY: Optional[str] = None
    LANGSMITH_PROJECT: str = "antifraud-video-agent"
    PROMETHEUS_ENABLED: bool = True
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_PER_HOUR: int = 1000
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


settings = get_settings()
