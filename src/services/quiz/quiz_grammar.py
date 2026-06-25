import json
import re
from src.utils.file_loader import load_text
from src.config.logger import get_logger

logger = get_logger(__name__)


def apply_quiz_generation_grammar(content: str) -> dict:
    """
    Valida y estructura el contenido generado según la gramática del quiz.
    Extrae el JSON, asegura que tenga la estructura esperada y lo retorna.
    """
    grammar = load_text("quiz_generation.gbnf")
    if not grammar:
        logger.warning("[GRAMMAR] Grammar file not found, returning raw content")
        return json.loads(content)

    if "{" in content and "}" in content:
        content = content[content.find("{") : content.rfind("}") + 1]

    try:
        data = json.loads(content)
    except json.JSONDecodeError as e:
        logger.error(f"[GRAMMAR] Invalid JSON: {e}")
        raise Exception("La respuesta del LLM no tiene un formato JSON válido.")

    title = data.get("title", "")
    questions = data.get("questions", [])

    if not isinstance(questions, list) or len(questions) == 0:
        logger.warning("[GRAMMAR] No questions found in response")
        return data

    formatted = []
    for q in questions:
        formatted.append({
            "question": q.get("question", ""),
            "options": q.get("options", []),
            "solutions": q.get("solutions", []),
            "cooldown": q.get("cooldown", 5),
            "time": q.get("time", 20),
        })

    result = {"title": title, "questions": formatted}
    logger.info(f"[GRAMMAR] Quiz response formatted — {len(formatted)} questions")
    return result
