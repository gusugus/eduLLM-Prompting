import requests
from src.config.settings import get_settings
from src.config.logger import get_logger

settings = get_settings()
logger = get_logger(__name__)

_rag_cache: dict[str, list[dict]] = {}
MIN_SCORE = settings.RAG_MIN_SCORE


def _query_rag(text: str, top_k: int = 3) -> list[dict]:
    raw_key = text.lower().strip()
    if raw_key in _rag_cache:
        logger.info(f"[RAG] Cache hit for: \"{text[:60]}...\"")
        return _rag_cache[raw_key]

    logger.info(f"[RAG] Querying RAG API: text=\"{text[:80]}...\" top_k={top_k}")
    headers = {}
    if settings.RAG_API_TOKEN:
        headers["Authorization"] = f"Bearer {settings.RAG_API_TOKEN}"
    try:
        resp = requests.post(
            f"{settings.RAG_API_URL}/api/rag/query",
            json={"text": text, "n_results": top_k},
            headers=headers,
            timeout=10,
        )
        if not resp.ok:
            logger.warning(f"[RAG] API error: {resp.status_code}")
            return []
        results = resp.json()
        logger.info(f"[RAG] Got {len(results)} raw results from RAG")
        if results:
            top_score = results[0].get("score", 0)
            logger.info(f"[RAG] Top score: {top_score:.4f}")
            filtered = [r for r in results if r.get("score", 0) >= MIN_SCORE]
            logger.info(f"[RAG] After score filter (>{MIN_SCORE}): {len(filtered)}/{len(results)} docs kept")
            _rag_cache[raw_key] = filtered
            return filtered
        _rag_cache[raw_key] = []
        return []
    except requests.exceptions.ConnectionError:
        logger.warning("[RAG] RAG API not reachable")
        return []
    except Exception as e:
        logger.warning(f"[RAG] Search error: {e}")
    return []


def search(query: str, top_k: int = 3) -> list[str]:
    results = _query_rag(query, top_k)
    return [r["document"] for r in results]


def get_context_for_prompt(query: str, top_k: int = 3) -> str:
    if not settings.RAG_ENABLED:
        return ""
    docs = search(query, top_k)
    if not docs:
        logger.info(f"[RAG] No relevant docs (score>{MIN_SCORE}) for: \"{query[:60]}...\"")
        return ""
    context = "\n\n---\n\n".join(docs)
    logger.info(f"[RAG] Context built: {len(docs)} docs, {len(context)} chars")
    return f"=== CONTEXTO DE CONOCIMIENTO (RAG) ===\n{context}\n=== FIN DEL CONTEXTO DE CONOCIMIENTO (RAG) ===\n\n"


def get_context_for_questions(questions: list[str], top_k: int = 3) -> str:
    if not settings.RAG_ENABLED or not questions:
        return ""
    all_docs: list[str] = []
    seen_docs: set[str] = set()
    for q in questions:
        logger.info(f"[RAG] Querying RAG for question: \"{q[:60]}...\"")
        results = _query_rag(q, top_k)
        for r in results:
            doc = r["document"]
            if doc not in seen_docs:
                seen_docs.add(doc)
                all_docs.append(doc)
    if not all_docs:
        return ""
    context = "\n\n---\n\n".join(all_docs)
    logger.info(f"[RAG] Combined context from {len(questions)} questions: {len(all_docs)} unique docs, {len(context)} chars")
    return f"=== CONTEXTO DE CONOCIMIENTO (RAG) ===\n{context}\n=== FIN DEL CONTEXTO DE CONOCIMIENTO (RAG) ===\n\n"
