import uuid
import time
from flask import request
from src.services.tutor.chat_orchestrator import stream_tutor_response
from src.services.quiz.quiz_generator import generate_quiz_content
from src.services.profesor.profesor_client import save_quiz, transform_quiz_to_profesor_format
from src.services.retroalimentacion import retroalimentacion_service
from src.database.repositories.preguntas_falladas_repository import PreguntasFalladasRepository
from src.database.connection import DatabaseConnection
from src.config.settings import get_settings
from src.config.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()

_preguntas_repository: PreguntasFalladasRepository | None = None

_preguntas_cache: dict[int, tuple[float, list]] = {}
_cache_order: list[int] = []


def _get_preguntas_repo() -> PreguntasFalladasRepository | None:
    global _preguntas_repository
    if _preguntas_repository is None:
        try:
            session = DatabaseConnection.get_session()
            _preguntas_repository = PreguntasFalladasRepository(session)
        except RuntimeError as e:
            logger.warning(f"PreguntasFalladasRepository not available: {e}")
            return None
    return _preguntas_repository


def _get_preguntas_cached(id_partida_estudiante: int) -> list | None:
    now = time.time()
    evict = settings.CACHE_FAILED_QUESTIONS_EVICT
    max_size = settings.CACHE_FAILED_QUESTIONS_MAX

    cached = _preguntas_cache.get(id_partida_estudiante)
    if cached:
        age = now - cached[0]
        if age >= evict:
            del _preguntas_cache[id_partida_estudiante]
            _cache_order.remove(id_partida_estudiante)
            logger.info(f"[CACHE] Evicted partida_estudiante_id={id_partida_estudiante} (age={age:.0f}s)")
        else:
            logger.info(f"[CACHE] Hit for partida_estudiante_id={id_partida_estudiante}")
            return cached[1]

    repo = _get_preguntas_repo()
    if not repo:
        return None

    try:
        preguntas = repo.get_by_partida_estudiante(id_partida_estudiante)
        _preguntas_cache[id_partida_estudiante] = (now, preguntas)
        _cache_order.append(id_partida_estudiante)
        if len(_cache_order) > max_size:
            oldest = _cache_order.pop(0)
            _preguntas_cache.pop(oldest, None)
            logger.info(f"[CACHE] Evicted oldest partida_estudiante_id={oldest} (max_size={max_size})")
        logger.info(f"[CACHE] Stored {len(preguntas)} questions for partida_estudiante_id={id_partida_estudiante} (evict={evict}s, cache_size={len(_cache_order)})")
        return preguntas
    except Exception as e:
        logger.error(f"[CACHE] Error fetching from DB: {e}")
        return None


def register_handlers(sio):
    @sio.on("connect")
    def on_connect(*args):
        logger.info(f"[SOCKET] Client connected")

    @sio.on("disconnect")
    def on_disconnect(sid):
        logger.info(f"[SOCKET] Client disconnected: {sid}")

    @sio.on("tutor:ask")
    def handle_tutor_ask(data):
        sid = request.sid
        session_id = data.get("sessionId", sid)
        token = request.cookies.get(settings.AUTH_COOKIE_NAME)
        message = data.get("message", "")
        history = data.get("history", [])
        preguntas = data.get("preguntas", [])
        if not isinstance(preguntas, list):
            preguntas = []
        materia = data.get("materia", "")
        id_partida_estudiante = data.get("idPartidaEstudiante")

        if id_partida_estudiante:
            db_preguntas = _get_preguntas_cached(int(id_partida_estudiante))
            if db_preguntas is not None:
                preguntas = db_preguntas
                logger.info(f"[TUTOR] Using {len(preguntas)} failed questions from DB for partida_estudiante_id={id_partida_estudiante}")

        logger.info(f"[TUTOR] ask from {session_id}: {message[:50]}...")

        def process():
            try:
                stream = stream_tutor_response(
                    session_id, message, history, preguntas, materia, token=token
                )
                first = next(stream, None)
                interaction_id = str(uuid.uuid4())

                full_response = []
                for chunk in stream:
                    if chunk["content"] or chunk["thought"]:
                        sio.emit(
                            "tutor:chunk",
                            {
                                "content": chunk["content"],
                                "thought": chunk["thought"],
                            },
                            room=sid,
                        )
                        if chunk["content"]:
                            full_response.append(chunk["content"])
                    if chunk["stop"]:
                        stats = chunk["stats"]
                        logger.info(
                            f"[TUTOR] Completed. Tokens: {stats.get('total_tokens', 0)}"
                        )

                        response_text = "".join(full_response)
                        _guardar_retroalimentacion(
                            id_partida_estudiante,
                            preguntas,
                            message,
                            response_text,
                            interaction_id=interaction_id,
                        )

                        sio.emit("tutor:completed", room=sid)
            except Exception as e:
                logger.error(f"[TUTOR] Error: {e}")
                sio.emit("tutor:error", {"message": "No es posible conectar al LLM"}, room=sid)

        sio.start_background_task(process)

    @sio.on("tutor:getFailedQuestions")
    def handle_get_failed_questions(data):
        sid = request.sid
        session_id = data.get("sessionId", sid)
        logger.info(f"[TUTOR] getFailedQuestions from {session_id}")
        sio.emit("tutor:failedQuestions", {"questions": []}, room=sid)

    @sio.on("professor:generateQuiz")
    def handle_generate_quiz(data):
        sid = request.sid
        token = request.cookies.get(settings.AUTH_COOKIE_NAME)
        cantidad = data.get("cantidad", 5)
        nombre = data.get("nombre", "Quiz")
        temas = data.get("temas", [])
        observaciones = data.get("observaciones", "")
        profesor_id = data.get("profesor_id")
        materia_id = data.get("materia_id")
        pedagogia = data.get("pedagogia") or {}

        logger.info(f"[PROFESSOR] generateQuiz: {nombre}, {cantidad} preguntas, temas={temas}")

        def process():
            id_prueba = None
            try:
                params = {
                    "cantidad": cantidad,
                    "nombre": nombre,
                    "temas": temas,
                    "observaciones": observaciones,
                    "pedagogia": pedagogia,
                }
                logger.info(f"[PROFESSOR] Generating quiz with params: {params}")
                quiz = generate_quiz_content(params, token=token)
                logger.info(f"[PROFESSOR] Quiz generated: {len(quiz.get('questions', []))} questions")

                if profesor_id and materia_id:
                    try:
                        quiz_data = transform_quiz_to_profesor_format(
                            quiz,
                            profesor_id=int(profesor_id),
                            materia_id=int(materia_id),
                            titulo=nombre,
                        )
                        result = save_quiz(quiz_data, token=token)
                        if result.get("success"):
                            id_prueba = result.get("data", {}).get("id_prueba")
                            logger.info(f"[PROFESSOR] Quiz saved to profesor-back, id_prueba={id_prueba}")
                        else:
                            logger.warning(f"[PROFESSOR] Quiz generated but not saved: {result.get('msg')}")
                    except Exception as e:
                        logger.error(f"[PROFESSOR] Error saving quiz: {e}")

                quiz["profesor_id"] = int(profesor_id) if profesor_id else None
                quiz["materia_id"] = int(materia_id) if materia_id else None
                quiz["esIA"] = True
                quiz["title"] = nombre
                sio.emit("professor:quizGenerated", {"quiz": quiz, "id_prueba": id_prueba})
            except Exception as e:
                logger.error(f"[PROFESSOR] Error generating quiz: {e}")
                sio.emit("professor:error", {"message": "Error al generar las Preguntas"})

        sio.start_background_task(process)


def _guardar_retroalimentacion(
    id_partida_estudiante, preguntas, prompt_text, response_text, interaction_id=None
):
    if not id_partida_estudiante:
        return
    modelo = settings.EXTERNAL_MODEL_LLM or settings.LLM_MODEL_NAME
    retroalimentacion_service.guardar(
        partida_estudiante_id=int(id_partida_estudiante),
        preguntas_falladas=preguntas if preguntas else None,
        prompt_enviado=prompt_text,
        respuesta_llm=response_text,
        modelo_usado=modelo,
        interaction_id=interaction_id,
    )
