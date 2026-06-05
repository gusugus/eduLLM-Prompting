from src.utils.file_loader import load_text
from src.config.logger import get_logger

logger = get_logger(__name__)

QUIZ_KEYWORDS = ["pregunta", "opciones", "quiz", "cuestionario"]


def get_quiz_grammar() -> str:
    return load_text("json_quiz.gbnf")


def get_quiz_generation_grammar() -> str:
    return load_text("quiz_generation.gbnf")


def apply_quiz_grammar(options: dict) -> dict:
    grammar = get_quiz_grammar()
    if grammar:
        options["grammar"] = grammar
        logger.info("[GRAMMAR] JSON quiz grammar applied")
    return options


def apply_quiz_generation_grammar(options: dict) -> dict:
    grammar = get_quiz_generation_grammar()
    if grammar:
        options["grammar"] = grammar
        logger.info("[GRAMMAR] Quiz generation grammar applied")
    return options


def detect_and_apply_grammar(options: dict, message: str) -> dict:
    msg_lower = message.lower()
    if any(kw in msg_lower for kw in QUIZ_KEYWORDS):
        return apply_quiz_grammar(options)
    return options
