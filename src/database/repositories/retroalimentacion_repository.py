from sqlalchemy import text
from sqlalchemy.orm import Session as SASession
from src.database.models.retroalimentacion import Retroalimentacion
from src.config.logger import get_logger

logger = get_logger(__name__)


class RetroalimentacionRepository:

    def __init__(self, session: SASession):
        self._session = session

    def save(self, entity: Retroalimentacion) -> Retroalimentacion:
        self._session.add(entity)
        self._session.commit()
        self._session.refresh(entity)
        logger.info(f"Retroalimentacion saved: id={entity.id_retroalimentacion}")
        return entity

    def save_batch(self, entries: list[dict]) -> list[Retroalimentacion]:
        models = []
        for e in entries:
            e.pop("interaction_id", None)
            models.append(Retroalimentacion(**e))
        schema = Retroalimentacion.__table_args__.get("schema", "public")
        table = f"{schema}.{Retroalimentacion.__tablename__}"
        logger.info("=== SAVE_BATCH: guardando {} en {}.{} ===", len(models), schema, Retroalimentacion.__tablename__)
        for i, m in enumerate(models):
            logger.debug("Entry[{}]: partida_estudiante_id={} modelo={} prompt_len={} resp_len={}",
                         i, m.partida_estudiante_id, m.modelo_usado,
                         len(m.prompt_enviado) if m.prompt_enviado else 0,
                         len(m.respuesta_llm) if m.respuesta_llm else 0)
            self._session.add(m)
        try:
            logger.debug("Ejecutando flush + commit...")
            self._session.flush()
            self._session.commit()
            logger.info("COMMIT exitoso para {} entradas", len(models))
        except Exception as e:
            logger.error("ERROR en commit DB: {}", e)
            self._session.rollback()
            raise
        for model in models:
            self._session.refresh(model)
            logger.debug("Saved id_retroalimentacion={}", model.id_retroalimentacion)

        ids_tuple = tuple(m.id_retroalimentacion for m in models)
        sql = text(
            "SELECT COUNT(*) FROM {}.{} WHERE id_retroalimentacion IN :ids".format(
                schema, Retroalimentacion.__tablename__
            )
        )
        count = self._session.execute(sql, {"ids": ids_tuple}).scalar()
        logger.info("VERIFICACION: {} filas encontradas en {} para IDs={}", count, table, ids_tuple)

        logger.info("Batch saved: {} retroalimentaciones", len(models))
        return models
