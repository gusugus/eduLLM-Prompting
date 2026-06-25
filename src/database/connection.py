from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.orm import Session as SASession

from src.config.logger import get_logger

logger = get_logger(__name__)


class DatabaseConnection:
    _engine = None
    _session_factory = None

    @classmethod
    def initialize(cls, database_url: str):
        if not database_url:
            logger.warning("DATABASE_URL is empty — DB disabled")
            return
        cls._engine = create_engine(
            database_url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
            echo=False,
        )
        cls._session_factory = scoped_session(sessionmaker(bind=cls._engine))
        logger.info("Database connection pool initialized")

    @classmethod
    def get_session(cls) -> SASession:
        if cls._session_factory is None:
            raise RuntimeError(
                "Database not initialized — set DATABASE_URL"
            )
        return cls._session_factory()

    @classmethod
    def get_engine(cls):
        return cls._engine

    @classmethod
    def is_available(cls) -> bool:
        return cls._engine is not None

    @classmethod
    def close(cls):
        if cls._engine:
            cls._engine.dispose()
            logger.info("Database connection pool disposed")
