import json
from datetime import datetime
from src.database.connection import DatabaseConnection
from src.database.models.retroalimentacion import Retroalimentacion
from src.database.repositories.retroalimentacion_repository import RetroalimentacionRepository
from src.config.settings import get_settings
from src.config.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()


class RetroalimentacionService:

    def __init__(self, repository: RetroalimentacionRepository | None = None):
        self._repository = repository

    def _get_repository(self) -> RetroalimentacionRepository:
        if self._repository is not None:
            return self._repository
        session = DatabaseConnection.get_session()
        return RetroalimentacionRepository(session)

    def guardar(
        self,
        partida_estudiante_id: int,
        preguntas_falladas: list | None,
        prompt_enviado: str | None,
        respuesta_llm: str | None,
        modelo_usado: str | None = None,
    ) -> Retroalimentacion | None:
        try:
            entity = Retroalimentacion(
                partida_estudiante_id=partida_estudiante_id,
                preguntas_falladas=json.dumps(preguntas_falladas, ensure_ascii=False) if preguntas_falladas else None,
                prompt_enviado=prompt_enviado,
                respuesta_llm=respuesta_llm,
                modelo_usado=modelo_usado or settings.LLM_MODEL_NAME,
                fecha_creacion=datetime.utcnow(),
                usuario_creacion="system",
                fecha_modificacion=datetime.utcnow(),
                usuario_modificacion="system",
                estado=1,
            )
            repo = self._get_repository()
            saved = repo.save(entity)
            logger.info(f"Retroalimentacion guardada: id={saved.id_retroalimentacion}")
            return saved
        except Exception as e:
            logger.error(f"Error guardando retroalimentacion: {e}")
            return None
