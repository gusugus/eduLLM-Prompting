import requests
from src.services.llm.llm_client import get_completion_response
from src.services.quiz.quiz_grammar import apply_quiz_generation_grammar
from src.services.quiz.quiz_prompt_builder import build_quiz_prompt
from src.services.rag.context_retriever import get_context_by_subtema
from src.config.logger import get_logger

logger = get_logger(__name__)


def generate_quiz_content(params: dict, token: str | None = None) -> dict:
    subtemas = params.get("temas", [])
    contexto_rag = get_context_by_subtema(subtemas, token=token)
    params["contexto_rag"] = contexto_rag
    prompt = build_quiz_prompt(params)
    logger.info(f"[QUIZ] Prompt:\n{prompt}")

    options = {"stream": False, "temperature": 0.7, "max_tokens": 2048}

    try:
        response = get_completion_response(prompt, options)
        if not response.ok:
            raise Exception(f"LLM Error al responder con status: {response.status_code}")

        result = response.json()
        if not isinstance(result, dict):
            logger.error(f"[QUIZ] Unexpected response type: {type(result).__name__}")
            raise Exception("Formato de respuesta inesperado del LLM")
        content = result.get("content", "")
        logger.info(content)
        return apply_quiz_generation_grammar(content)
    except requests.exceptions.ConnectionError:
        logger.error("[QUIZ] LLM server not reachable")
        raise Exception("El servidor LLM no está respondiendo.")
    except Exception as e:
        logger.error(f"[QUIZ] Error: {e}")
        raise
