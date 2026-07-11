from pathlib import Path
from flask import request, jsonify, send_file

from src.services.quiz.quiz_generator import generate_quiz_content
from src.services.profesor.profesor_client import save_quiz, transform_quiz_to_profesor_format
from src.config.logger import get_logger

logger = get_logger(__name__)

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
QUIZZ_WEB = PROJECT_ROOT / "quizz-web" / "index.html"


def register_routes(bp):
    @bp.route("/quiz")
    @bp.route("/api/quiz")
    def quizz_web():
        return send_file(str(QUIZZ_WEB))

    @bp.route("/api/quiz/generate", methods=["POST"])
    @bp.route("/api/generate-quiz", methods=["POST"])
    def generate_quiz():
        data = request.get_json(silent=True) or {}
        cantidad = data.get("cantidad", 5)
        nombre = data.get("nombre", "Quiz")
        temas = data.get("temas", [])
        observaciones = data.get("observaciones", "")
        profesor_id = data.get("profesor_id")
        materia_id = data.get("materia_id")
        pedagogia = data.get("pedagogia") or {}

        if cantidad > 9:
            return jsonify({"success": False, "msg": "El máximo de preguntas permitidas es 9."}), 400

        logger.info(f"[QUIZ-API] generate: {nombre}, {cantidad} preguntas, temas={temas}")

        params = {
            "cantidad": cantidad,
            "nombre": nombre,
            "temas": temas,
            "observaciones": observaciones,
            "pedagogia": pedagogia,
        }

        try:
            
            quiz = generate_quiz_content(params, token=request.jwt_token)
            """
            quiz_json_string = {
  "esIA": true,
  "materia_id": 1,
  "profesor_id": 1,
  "questions": [
    {
      "cooldown": 15,
      "options": [
        "Utiliza tres palabras en latín para nombrar a cada especie.",
        "Consta de dos partes: el género con inicial mayúscula y el epíteto específico en minúscula.",
        "Se escribe sin cursiva y con mayúsculas en ambas partes.",
        "Incluye el nombre del descubridor después del epíteto."
      ],
      "question": "¿Cuál es la característica principal de la nomenclatura binomial linneana?",
      "solutions": [
        1
      ],
      "time": 20
    },
    {
      "cooldown": 15,
      "options": [
        "Que pertenecen a la misma especie.",
        "Que tienen el mismo epíteto específico.",
        "Que su nombre científico comienza con la misma palabra en mayúscula.",
        "Que fueron descubiertos en el mismo año."
      ],
      "question": "Según el sistema de Linneo, ¿qué indica que dos organismos comparten el mismo género?",
      "solutions": [
        2
      ],
      "time": 20
    }
  ],
  "title": "Cuestionario integrado - 2026-06-17 11:02"
}
            
            import json
            quiz = json.loads(quiz_json_string)
            """
            
            logger.info(f"[QUIZ-API] Generated {len(quiz.get('questions', []))} questions")
        except Exception as e:
            logger.error(f"[QUIZ-API] Error generating quiz: {e}")
            return jsonify({"success": False, "msg": "Error al generar las preguntas"}), 500
        
        quiz["profesor_id"] = int(profesor_id) if profesor_id else None
        quiz["materia_id"] = int(materia_id) if materia_id else None
        quiz["esIA"] = True
        quiz["title"]=nombre

        if profesor_id and materia_id:
            try:
                quiz_data = transform_quiz_to_profesor_format(
                    quiz,
                    profesor_id=int(profesor_id),
                    materia_id=int(materia_id),
                    titulo=nombre,
                )
                result = save_quiz(quiz_data, token=request.jwt_token)
                logger.debug(result)
                if result.get("success"):
                    id_prueba = result.get("data", {}).get("id_prueba")
                    logger.info(f"[QUIZ-API] Quiz saved to profesor-back, id_prueba={id_prueba}")
                    return jsonify({
                        "success": True,
                        "msg": "Cuestionario creado y guardado",
                        "quiz": quiz,
                        "id_prueba": id_prueba,
                    })
                else:
                    logger.warning(f"[QUIZ-API] Quiz generated but not saved: {result.get('msg')}")
                    return jsonify({"success": True, "msg": "Cuestionario generado pero no se pudo guardar", "quiz": quiz, "id_prueba": None})
            except Exception as e:
                logger.error(f"[QUIZ-API] Error saving quiz: {e}")
                return jsonify({"success": True, "msg": "Cuestionario generado pero error al guardar", "quiz": quiz, "id_prueba": None})
        else:
            logger.info("[QUIZ-API] No profesor_id/materia_id, returning quiz without saving")
            return jsonify({"success": True, "msg": "Cuestionario no generado", "quiz": quiz})
