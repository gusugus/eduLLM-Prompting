import json
import requests
from src.services.llm.llamacpp_client import get_completion_response
from src.services.grammar.quiz_grammar import apply_quiz_generation_grammar
from src.services.grammar.quiz_prompt_builder import build_quiz_prompt
from src.config.logger import get_logger

logger = get_logger(__name__)


def generate_quiz_content(params: dict) -> dict:
    prompt = build_quiz_prompt(params)
    logger.info(f"[QUIZ] Prompt:\n{prompt}")

    options = {"stream": False, "temperature": 0.7, "max_tokens": 2048}
    apply_quiz_generation_grammar(options)

    try:
        response = get_completion_response(prompt, options)
        if not response.ok:
            raise Exception(f"LLM Error: {response.status_code}")

        result = response.json()
        content = result.get("content", "")

        if "{" in content and "}" in content:
            content = content[content.find("{") : content.rfind("}") + 1]

        return json.loads(content)
    except requests.exceptions.ConnectionError:
        logger.error("[QUIZ] LLM server not reachable")
        raise Exception("El servidor LLM no está respondiendo.")
    except Exception as e:
        logger.error(f"[QUIZ] Error: {e}")
        raise
