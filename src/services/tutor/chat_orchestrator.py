from src.services.rag.context_retriever import get_context_for_prompt, get_context_for_questions
from src.services.tutor.prompt_builder import build_tutor_prompt
from src.services.tutor.prompt_formatters import build_general_prompt
from src.services.llm.llamacpp_client import (
    get_completion_response,
    get_chat_completion_response,
)
from src.services.llm.response_parser import parse_llamacpp_line
from src.services.grammar.quiz_grammar import detect_and_apply_grammar
from src.config.settings import get_settings
from src.config.logger import get_logger

settings = get_settings()
logger = get_logger(__name__)


def stream_tutor_response(session_id, message, history, preguntas, materia):
    is_tutor_mode = bool(preguntas or materia or history)
    contexto_rag = ""

    if is_tutor_mode and preguntas:
        logger.info(f"[TUTOR] Building RAG context from {len(preguntas)} wrong questions")
        preguntas_text = []
        for q in preguntas:
            question = q.get("question", "")
            correct = q.get("correctAnswer", [])
            correct_str = ", ".join(correct) if isinstance(correct, list) else str(correct)
            if question:
                preguntas_text.append(question)
                logger.info(f"[TUTOR] RAG query (question): \"{question[:80]}...\"")
            if correct_str:
                preguntas_text.append(correct_str)
                logger.info(f"[TUTOR] RAG query (answer): \"{correct_str[:80]}...\"")
        contexto_rag = get_context_for_questions(preguntas_text, top_k=2)
        logger.info(f"[TUTOR] RAG context prepared (from questions): {len(contexto_rag)} chars")
    else:
        logger.info(f"[TUTOR] Getting RAG context for message: \"{message[:60]}...\"")
        contexto_rag = get_context_for_prompt(message)

    if is_tutor_mode:
        prompt = build_tutor_prompt(message, preguntas, materia, history, contexto_rag)
        logger.info(f"[TUTOR] Tutor mode: preguntas={len(preguntas) if preguntas else 0}, materia={materia}")
    else:
        prompt = build_general_prompt(message, contexto_rag)
        logger.info("[TUTOR] General mode (free chat)")

    logger.debug(f"[TUTOR] PROMPT SENT TO LLM: {prompt}\n")

    options = {"stream": True, "temperature": 0.7, "thinking": True}

    if not is_tutor_mode:
        options = detect_and_apply_grammar(options, message)

    logger.info(f"[TUTOR] Sending request to LLM at {settings.LLAMACPP_URL} (stream=True, USE_CHAT_COMPLETIONS={settings.USE_CHAT_COMPLETIONS})")

    if settings.USE_CHAT_COMPLETIONS:
        response = get_chat_completion_response([{"role": "user", "content": prompt}], options)
    else:
        response = get_completion_response(prompt, options)

    if not response.ok:
        logger.error(f"[TUTOR] LLM returned error: {response.status_code}")
        raise Exception(f"LLM Error: {response.status_code}")

    logger.info(f"[TUTOR] LLM connected, streaming response...")
    chunk_count = 0
    for line in response.iter_lines():
        if not line:
            continue
        raw_line = line.decode("utf-8")
        result = parse_llamacpp_line(raw_line)
        if result:
            chunk_count += 1
            if chunk_count == 1:
                logger.info(f"[TUTOR] First LLM chunk received: \"{result[0][:60]}...\"")
            yield {
                "content": result[0],
                "thought": result[1],
                "stats": result[2],
                "stop": result[3],
            }
    logger.info(f"[TUTOR] Streaming finished: {chunk_count} chunks total")
