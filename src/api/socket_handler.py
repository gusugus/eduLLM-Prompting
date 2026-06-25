from flask import request
from src.services.tutor.chat_orchestrator import stream_tutor_response
from src.services.quiz.quiz_generator import generate_quiz_content
from src.services.profesor.profesor_client import save_quiz
from src.services.retroalimentacion.retroalimentacion_service import RetroalimentacionService
from src.config.settings import get_settings
from src.config.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()

_retroalimentacion_service: RetroalimentacionService | None = None


def _get_retro_service() -> RetroalimentacionService | None:
    global _retroalimentacion_service
    if _retroalimentacion_service is None:
        try:
            _retroalimentacion_service = RetroalimentacionService()
        except RuntimeError:
            logger.warning("RetroalimentacionService not available — DB may be disabled")
            return None
    return _retroalimentacion_service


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

        logger.info(f"[TUTOR] ask from {session_id}: {message[:50]}...")

        def process():
            try:
                stream = stream_tutor_response(
                    session_id, message, history, preguntas, materia, token=token
                )
                first = next(stream, None)
                prompt_text = first.get("prompt") if first else None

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
                            prompt_text,
                            response_text,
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

        logger.info(f"[PROFESSOR] generateQuiz: {nombre}, {cantidad} preguntas, temas={temas}")

        def process():
            try:
                params = {
                    "cantidad": cantidad,
                    "nombre": nombre,
                    "temas": temas,
                    "observaciones": observaciones,
                }
                logger.info(f"[PROFESSOR] Generating quiz with params: {params}")
                quiz = generate_quiz_content(params, token=token)
                logger.info(f"[PROFESSOR] Quiz generated: {len(quiz.get('questions', []))} questions")

                if profesor_id and materia_id:
                    try:
                        result = save_quiz(quiz, int(profesor_id), int(materia_id), nombre, token=token)
                        if result.get("success"):
                            logger.info(f"[PROFESSOR] Quiz saved to profesor-back")
                        else:
                            logger.warning(f"[PROFESSOR] Quiz generated but not saved: {result.get('msg')}")
                    except Exception as e:
                        logger.error(f"[PROFESSOR] Error saving quiz: {e}")

                quiz["profesor_id"] = int(profesor_id) if profesor_id else None
                quiz["materia_id"] = int(materia_id) if materia_id else None
                quiz["esIA"] = True
                sio.emit("professor:quizGenerated", {"quiz": quiz}, room=sid)
            except Exception as e:
                logger.error(f"[PROFESSOR] Error generating quiz: {e}")
                sio.emit("professor:error", {"message": "Error al generar las Preguntas"}, room=sid)

        sio.start_background_task(process)


def _guardar_retroalimentacion(
    id_partida_estudiante, preguntas, prompt_text, response_text
):
    if not id_partida_estudiante:
        return
    service = _get_retro_service()
    if service is None:
        return
    try:
        modelo = settings.EXTERNAL_MODEL_LLM or settings.LLM_MODEL_NAME
        service.guardar(
            partida_estudiante_id=int(id_partida_estudiante),
            preguntas_falladas=preguntas if preguntas else None,
            prompt_enviado=prompt_text,
            respuesta_llm=response_text,
            modelo_usado=modelo,
        )
    except Exception as e:
        logger.error(f"Error guardando retroalimentacion: {e}")
