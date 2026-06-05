from flask import request
from src.services.tutor.chat_orchestrator import stream_tutor_response
from src.services.grammar.quiz_generator import generate_quiz_content
from src.config.logger import get_logger

logger = get_logger(__name__)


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
        message = data.get("message", "")
        history = data.get("history", [])
        preguntas = data.get("preguntas")
        materia = data.get("materia", "")

        logger.info(f"[TUTOR] ask from {session_id}: {message[:50]}...")

        def process():
            try:
                for chunk in stream_tutor_response(
                    session_id, message, history, preguntas, materia
                ):
                    if chunk["content"] or chunk["thought"]:
                        sio.emit(
                            "tutor:chunk",
                            {
                                "content": chunk["content"],
                                "thought": chunk["thought"],
                            },
                            room=sid,
                        )
                    if chunk["stop"]:
                        stats = chunk["stats"]
                        logger.info(
                            f"[TUTOR] Completed. Tokens: {stats.get('total_tokens', 0)}"
                        )
                        sio.emit("tutor:completed", room=sid)
            except Exception as e:
                logger.error(f"[TUTOR] Error: {e}")
                sio.emit("tutor:error", {"message": str(e)}, room=sid)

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
        cantidad = data.get("cantidad", 5)
        nombre = data.get("nombre", "Quiz")
        temas = data.get("temas", [])
        observaciones = data.get("observaciones", "")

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
                quiz = generate_quiz_content(params)
                logger.info(f"[PROFESSOR] Quiz generated: {len(quiz.get('questions', []))} questions")
                sio.emit("professor:quizGenerated", {"quiz": quiz}, room=sid)
            except Exception as e:
                logger.error(f"[PROFESSOR] Error generating quiz: {e}")
                sio.emit("professor:error", {"message": str(e)}, room=sid)

        sio.start_background_task(process)
