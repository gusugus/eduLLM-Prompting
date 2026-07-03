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

    _raw_db_url: str = os.getenv("DATABASE_URL") or (
        f"postgresql://{os.getenv('DB_USER', 'admin')}:{os.getenv('DB_PASSWORD', 'admin')}"
        f"@{os.getenv('DB_HOST', 'localhost')}:{os.getenv('DB_PORT', '5432')}"
        f"/{os.getenv('DB_NAME', 'edu_llm')}"
    )
    DATABASE_URL: str = _raw_db_url.split("?")[0]
    DB_SCHEMA: str = os.getenv("DB_SCHEMA", "comun")

    CACHE_FAILED_QUESTIONS_EVICT: int = int(os.getenv("CACHE_FAILED_QUESTIONS_EVICT", "1800"))
    CACHE_FAILED_QUESTIONS_MAX: int = int(os.getenv("CACHE_FAILED_QUESTIONS_MAX", "40"))

    QUIZ_MAX_TOKENS: int = int(os.getenv("QUIZ_MAX_TOKENS", "8192"))
    QUIZ_TEMPERATURE: float = float(os.getenv("QUIZ_TEMPERATURE", "0.7"))

    RETRO_FEEDBACK_BATCH_SIZE: int = int(os.getenv("RETRO_FEEDBACK_BATCH_SIZE", "20"))
    RETRO_FEEDBACK_FLUSH_INTERVAL: int = int(os.getenv("RETRO_FEEDBACK_FLUSH_INTERVAL", "180"))
    RETRO_FEEDBACK_MAX_BUFFER: int = int(os.getenv("RETRO_FEEDBACK_MAX_BUFFER", "100"))


_settings = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
