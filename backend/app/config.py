import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    # API Keys (use env vars in production)
    DAILY_API_KEY = os.getenv("DAILY_API_KEY", "mock_key")
    IPROOV_API_KEY = os.getenv("IPROOV_API_KEY", "mock_key")
    PINDROP_API_KEY = os.getenv("PINDROP_API_KEY", "mock_key")
    DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY", "mock_key")
    VAULT_TOKEN = os.getenv("VAULT_TOKEN", "mock_token")
    VAULT_URL = os.getenv("VAULT_URL", "http://localhost:8200")

    # LLM Config
    LLM_MODEL = os.getenv("LLM_MODEL", "grok-4")  # or claude-4, gemini-2.5-pro
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "mock_key")  # for langchain

    # App Config
    APP_NAME = "Anti-Fraud Video Agent"
    VERSION = "1.0.0"
    DEBUG = os.getenv("DEBUG", "false").lower() == "true"
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", 8000))

    # Monitoring
    LANGCHAIN_TRACING_V2 = os.getenv("LANGCHAIN_TRACING_V2", "true")
    LANGCHAIN_ENDPOINT = os.getenv("LANGCHAIN_ENDPOINT", "https://api.smith.langchain.com")
    LANGCHAIN_API_KEY = os.getenv("LANGCHAIN_API_KEY", "mock_key")

settings = Settings()