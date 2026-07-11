import csv
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from src.config.settings import get_settings
from src.services.llm.llm_client import get_completion_response
from src.services.quiz.quiz_grammar import apply_quiz_generation_grammar
from src.services.quiz.quiz_prompt_builder import build_quiz_prompt
from src.services.rag.context_retriever import get_context_by_subtema
from src.config.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent  # /app en el contenedor
CSV_PATH = str(PROJECT_ROOT / "logs" / "llm_timing.csv")
LLM_RESPONSES_DIR = PROJECT_ROOT / "logs" / "llm_responses"


def _sanitize_filename(s: str, max_len: int = 60) -> str:
    s = re.sub(r'[^\w\s-]', '', s)
    s = re.sub(r'[-\s]+', '_', s)
    return s.strip('_')[:max_len]


def _save_llm_response(content: str, params: dict, success: bool):
    os.makedirs(str(LLM_RESPONSES_DIR), exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    nombre = _sanitize_filename(params.get("nombre", "quiz"))
    status = "ok" if success else "error"
    filename = f"{ts}_{nombre}_{status}.json"
    record = {
        "timestamp": ts,
        "params": params,
        "success": success,
        "llm_response": content,
    }
    filepath = LLM_RESPONSES_DIR / filename
    filepath.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(f"[QUIZ] Saved LLM response to {filepath}")


def _save_timing_record(record: dict):
    os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)
    file_exists = os.path.isfile(CSV_PATH)
    with open(CSV_PATH, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(record.keys()))
        if not file_exists:
            writer.writeheader()
        writer.writerow(record)


def generate_quiz_content(params: dict, token: str | None = None) -> dict:
    subtemas = params.get("temas", [])
    contexto_rag = get_context_by_subtema(subtemas, token=token)
    params["contexto_rag"] = contexto_rag
    prompt = build_quiz_prompt(params)
    logger.info(f"[QUIZ] Prompt:\n{prompt}")

    options = {
        "stream": False, 
        "temperature": settings.QUIZ_TEMPERATURE, 
        #"max_tokens": settings.QUIZ_MAX_TOKENS
               }

    prompt_word_count = len(prompt.split())
    prompt_length_chars = len(prompt)
    t0 = time.perf_counter()
    success = False
    response_time_ms = 0

    content = ""
    try:
        response = get_completion_response(prompt, options)
        t1 = time.perf_counter()
        response_time_ms = round((t1 - t0) * 1000, 2)

        if not response.ok:
            raise Exception(f"LLM Error al responder con status: {response.status_code}")

        result = response.json()
        logger.info(f"[QUIZ] LLM raw response: {json.dumps(result, ensure_ascii=False)[:200]}")
        if not isinstance(result, dict):
            logger.error(f"[QUIZ] Unexpected response type: {type(result).__name__}")
            raise Exception("Formato de respuesta inesperado del LLM")
        content = result.get("content") or ""
        finish_reason = result.get("finish_reason")
        if finish_reason == "length":
            logger.warning(
                f"[QUIZ] LLM response was TRUNCATED (finish_reason=length) — "
                f"the JSON may be incomplete. content_length={len(content)} chars"
            )
        success = True
        logger.info(f"[QUIZ] Content extracted (first 500): {str(content)[:500]}")
        _save_llm_response(content, params, success=True)
        return apply_quiz_generation_grammar(content)
    except requests.exceptions.ConnectionError:
        logger.error("[QUIZ] LLM server not reachable")
        raise Exception("El servidor LLM no está respondiendo.")
    except Exception as e:
        if content:
            _save_llm_response(content, params, success=False)
            logger.error(f"[QUIZ] Raw content that failed:\n{content}")
        logger.error(f"[QUIZ] Error: {e}")
        raise
    finally:
        model_name = settings.EXTERNAL_MODEL_LLM or settings.LLM_MODEL_NAME
        _save_timing_record({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "prompt_word_count": prompt_word_count,
            "prompt_length_chars": prompt_length_chars,
            "response_time_ms": response_time_ms,
            "num_questions": params.get("cantidad", 0),
            "num_subtemas": len(subtemas),
            "model": model_name,
            "success": success,
        })
        logger.info(
            f"[TIMING] LLM responded in {response_time_ms}ms | "
            f"{prompt_word_count} words | "
            f"{params.get('cantidad', 0)} questions | "
            f"{len(subtemas)} subtemas | "
            f"success={success}"
        )
