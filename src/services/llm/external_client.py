import json
import requests
from src.config.settings import get_settings
from src.config.logger import get_logger

settings = get_settings()
logger = get_logger(__name__)


class _NormalizedResponse:
    def __init__(self, original: requests.Response, extract_content: bool):
        self._original = original
        self._extract_content = extract_content
        self._parsed_json = None

    @property
    def ok(self):
        return self._original.ok

    @property
    def status_code(self):
        return self._original.status_code

    def json(self):
        if self._extract_content and self.ok:
            if self._parsed_json is None:
                data = self._original.json()
                choice = data.get("choices", [{}])[0]
                content = choice.get("message", {}).get("content", "")
                finish_reason = choice.get("finish_reason")
                if finish_reason == "length":
                    logger.warning(
                        f"[EXTERNAL-LLM] Response truncated (finish_reason=length) — "
                        f"content length={len(content)} chars"
                    )
                if not content:
                    logger.warning(f"[EXTERNAL-LLM] Empty content in response — raw data: {json.dumps(data, ensure_ascii=False)[:200]}")
                self._parsed_json = {"content": content, "finish_reason": finish_reason}
            return self._parsed_json
        return self._original.json()

    def iter_lines(self, **kwargs):
        return self._original.iter_lines(**kwargs)

    def raise_for_status(self):
        self._original.raise_for_status()

    def __getattr__(self, name):
        return getattr(self._original, name)


def _build_headers():
    return {
        "Authorization": f"Bearer {settings.EXTERNAL_APIKEY_LLM}",
        "Content-Type": "application/json",
    }


def _build_payload(messages: list, options: dict) -> dict:
    payload = {
        "model": settings.EXTERNAL_MODEL_LLM,
        "messages": messages,
        "stream": options.get("stream", True),
        "temperature": options.get("temperature", 1),
    }
    if "max_tokens" in options:
        payload["max_tokens"] = options["max_tokens"]
    if "top_p" in options:
        payload["top_p"] = options["top_p"]
    return payload


def get_external_completion_response(prompt: str, options: dict = None):
    messages = [{"role": "user", "content": prompt}]
    return get_external_chat_completion_response(messages, options)


def get_external_chat_completion_response(messages: list, options: dict = None):
    if options is None:
        options = {}
    stream = options.get("stream", True)
    payload = _build_payload(messages, options)
    logger.info(
        f"[EXTERNAL-LLM] POST {settings.EXTERNAL_MODEL_LLM} | "
        f"stream={stream} messages={len(messages)}"
    )
    response = requests.post(
        settings.EXTERNAL_URL_LLM,
        json=payload,
        headers=_build_headers(),
        stream=stream,
        timeout=(5, 180) # (connect_timeout, read_timeout)
    )
    return _NormalizedResponse(response, extract_content=not stream)
