import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).parent.parent.parent
env_path = PROJECT_ROOT / ".env"
load_dotenv(dotenv_path=env_path, override=False)


class Settings:
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "5000"))
    DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"
    SECRET_KEY: str = os.getenv("SECRET_KEY")

    LLAMACPP_URL: str = os.getenv("LLAMACPP_URL", "http://localhost:8080")
    USE_CHAT_COMPLETIONS: bool = os.getenv("USE_CHAT_COMPLETIONS", "false").lower() == "true"

    RAG_ENABLED: bool = os.getenv("RAG_ENABLED", "false").lower() == "true"
    RAG_API_URL: str = os.getenv("RAG_API_URL")
    RAG_MIN_SCORE: float = float(os.getenv("RAG_MIN_SCORE", "0.7"))
    RAG_API_TOKEN: str = os.getenv("RAG_API_TOKEN", "")
    AUTH_COOKIE_NAME: str = os.getenv("AUTH_COOKIE_NAME")

    PROFESOR_API_URL: str = os.getenv("PROFESOR_API_URL")

    EXTERNAL_FLAG_LLM: bool = os.getenv("EXTERNAL_FLAG_LLM", "false").lower() == "true"
    EXTERNAL_URL_LLM: str = os.getenv("EXTERNAL_URL_LLM")
    EXTERNAL_APIKEY_LLM: str = os.getenv("EXTERNAL_APIKEY_LLM")
    EXTERNAL_MODEL_LLM: str = os.getenv("EXTERNAL_MODEL_LLM")
    LLM_MODEL_NAME: str = os.getenv("LLM_MODEL_NAME", "llama.cpp")

    DATABASE_URL: str = os.getenv("DATABASE_URL", "")


_settings = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
