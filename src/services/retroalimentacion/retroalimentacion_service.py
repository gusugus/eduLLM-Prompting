from datetime import datetime, timezone
from typing import Callable
from src.database.connection import DatabaseConnection
from src.database.models.retroalimentacion import Retroalimentacion
from src.database.repositories.retroalimentacion_repository import RetroalimentacionRepository
from src.services.retroalimentacion.retroalimentacion_buffer import RetroalimentacionBuffer
from src.config.settings import get_settings
from src.config.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()

_repo_factory: Callable[[], RetroalimentacionRepository] | None = None
_buffer: RetroalimentacionBuffer | None = None


def _get_repository() -> RetroalimentacionRepository:
    session = DatabaseConnection.get_session()
    return RetroalimentacionRepository(session)


def init_buffer() -> RetroalimentacionBuffer | None:
    global _buffer
    if _buffer is not None:
        return _buffer
    try:
        _get_repository()
    except RuntimeError:
        logger.warning("Buffer no disponible — DB no configurada")
        return None
    _buffer = RetroalimentacionBuffer(
        repo_factory=_get_repository,
        batch_size=settings.RETRO_FEEDBACK_BATCH_SIZE,
        flush_interval=settings.RETRO_FEEDBACK_FLUSH_INTERVAL,
        max_buffer=settings.RETRO_FEEDBACK_MAX_BUFFER,
    )
    _buffer.start()
    return _buffer


def get_buffer() -> RetroalimentacionBuffer | None:
    return _buffer


def guardar(
    partida_estudiante_id: int,
    preguntas_falladas: list | None,
    prompt_enviado: str | None,
    respuesta_llm: str | None,
    modelo_usado: str | None = None,
    interaction_id: str | None = None,
) -> None:
    buf = get_buffer()
    if buf is None:
        return
    entry = {
        "interaction_id": interaction_id,
        "partida_estudiante_id": partida_estudiante_id,
        "preguntas_falladas": preguntas_falladas,
        "prompt_enviado": prompt_enviado,
        "respuesta_llm": respuesta_llm,
        "modelo_usado": modelo_usado or settings.LLM_MODEL_NAME,
        "fecha_creacion": datetime.now(timezone.utc),
        "usuario_creacion": None,
        "fecha_modificacion": datetime.now(timezone.utc),
        "usuario_modificacion": None,
        "estado": True,
    }
    buf.add(entry)
