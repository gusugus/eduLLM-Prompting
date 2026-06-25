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
