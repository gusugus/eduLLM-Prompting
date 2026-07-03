from sqlalchemy import text
from sqlalchemy.orm import Session as SASession
from src.config.logger import get_logger

logger = get_logger(__name__)


class PreguntasFalladasRepository:

    def __init__(self, session: SASession):
        self._session = session

    def get_by_partida_estudiante(self, partida_estudiante_id: int) -> list[dict]:
        sql = text("""
            SELECT
                question,
                "correctAnswer",
                "studentAnswer",
                retroalimentacion
            FROM comun.vw_preguntas_falladas
            WHERE partida_estudiante_id = :pid
            ORDER BY question
        """)
        rows = self._session.execute(sql, {"pid": partida_estudiante_id}).mappings().all()
        logger.info(f"[PREGUNTAS] Found {len(rows)} failed questions for partida_estudiante_id={partida_estudiante_id}")
        result = []
        for row in rows:
            result.append({
                "question": row["question"],
                "correctAnswer": list(row["correctAnswer"]) if row["correctAnswer"] else [],
                "studentAnswer": row["studentAnswer"] or "No respondió",
                "retroalimentacion": row["retroalimentacion"] or "",
            })
        return result
