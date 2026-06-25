import requests
from src.config.settings import get_settings
from src.config.logger import get_logger
from cachetools import TTLCache

settings = get_settings()
logger = get_logger(__name__)

#_rag_cache: dict[str, list[dict]] = {}
_rag_cache = TTLCache(maxsize=200, ttl=300)


def _query_rag(text: str, top_k: int = 3, token: str | None = None) -> list[dict]:
    raw_key = text.lower().strip()
    if raw_key in _rag_cache:
        logger.info(f"[RAG] Cache hit for: \"{text[:60]}...\"")
        return _rag_cache[raw_key]

    logger.info(f"[RAG] Querying RAG API: text=\"{text[:80]}...\" top_k={top_k}")
    headers = {}
    bearer = token or settings.RAG_API_TOKEN
    if bearer:
        headers["Authorization"] = f"Bearer {bearer}"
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
        _rag_cache[raw_key] = results
        logger.info(f"[RAG] Got {len(results)} raw results from RAG")
        return results
    except requests.exceptions.ConnectionError as ex:
        logger.warning(f"[RAG] RAG API not reachable {settings.RAG_API_URL} {ex}")
        return []
    except Exception as e:
        logger.warning(f"[RAG] Search error: {e}")
        return []


def search(query: str, top_k: int = 3, token: str | None = None) -> list[str]:
    results = _query_rag(query, top_k, token=token)
    return [r["document"] for r in results]


def get_context_for_prompt(query: str, top_k: int = 3, token: str | None = None) -> str:
    if not settings.RAG_ENABLED:
        return ""
    docs = search(query, top_k, token=token)
    if not docs:
        logger.info(f"[RAG] No relevant docs for: \"{query[:60]}...\"")
        return ""
    context = "\n\n---\n\n".join(docs)
    logger.info(f"[RAG] Context built: {len(docs)} docs, {len(context)} chars")
    return f"=== CONTEXTO DE CONOCIMIENTO (RAG) ===\n{context}\n=== FIN DEL CONTEXTO DE CONOCIMIENTO (RAG) ===\n\n"


def get_context_for_questions(questions: list[str], top_k: int = 3, token: str | None = None) -> str:
    if not settings.RAG_ENABLED or not questions:
        return ""
    all_docs: list[str] = []
    seen_docs: set[str] = set()
    for q in questions:
        logger.info(f"[RAG] Querying RAG for question: \"{q[:60]}...\"")
        results = _query_rag(q, top_k, token=token)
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

def get_context_by_subtema(subtemas: list[str], token: str | None = None) -> str:
    if not settings.RAG_ENABLED or not subtemas:
        return ""
    headers = {}
    bearer = token or settings.RAG_API_TOKEN
    if bearer:
        headers["Authorization"] = f"Bearer {bearer}"
    logger.info(f"[RAG] Querying by subtemas={subtemas}")
    try:
        resp = requests.post(
            f"{settings.RAG_API_URL}/api/rag/query-by-subtema",
            json={"subtemas": subtemas},
            headers=headers,
            timeout=10,
        )
        if not resp.ok:
            logger.warning(f"[RAG] query-by-subtema error: {resp.status_code}")
            return ""
        results: list = resp.json()
        logger.info(f"[RAG] Got {len(results)} subtema groups from RAG")
        all_docs: list[str] = []
        seen: set[str] = set()
        for group in results:
            subtema_name = group.get("subtema", "")
            documentos = group.get("documentos", [])
            logger.info(f"[RAG] Subtema \"{subtema_name}\": {len(documentos)} docs")
            for d in documentos:
                doc_text = d.get("document", "")
                if doc_text and doc_text not in seen:
                    seen.add(doc_text)
                    all_docs.append(doc_text)
        if not all_docs:
            logger.info("[RAG] No docs found for subtemas")
            return ""
        context = "\n\n---\n\n".join(all_docs)
        logger.info(f"[RAG] Context built from subtemas: {len(all_docs)} docs, {len(context)} chars")
        return f"=== CONTEXTO DE CONOCIMIENTO (RAG) ===\n{context}\n=== FIN DEL CONTEXTO DE CONOCIMIENTO (RAG) ===\n\n"
    except requests.exceptions.ConnectionError:
        logger.warning("[RAG] RAG API not reachable (query-by-subtema)")
        return ""
    except Exception as e:
        logger.warning(f"[RAG] Error in query-by-subtema: {e}")
        return ""
