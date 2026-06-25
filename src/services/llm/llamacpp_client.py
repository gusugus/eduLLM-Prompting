import requests
from src.config.settings import get_settings
from src.config.logger import get_logger

settings = get_settings()
logger = get_logger(__name__)


def get_completion_response(prompt: str, options: dict = None) -> requests.Response:
    if options is None:
        options = {}
    payload = {
        "prompt": prompt,
        "stream": options.get("stream", True),
        "temperature": options.get("temperature", 1),
        "thinking": options.get("thinking", True),
    }
    _apply_extra_options(payload, options)
    logger.info(f"[LLM] POST /completion to {settings.LLAMACPP_URL} | stream={payload['stream']} temp={payload['temperature']} prompt_len={len(prompt)}")
    logger.debug(f"[LLM] Payload keys: {list(payload.keys())}")
    return requests.post(
        f"{settings.LLAMACPP_URL}/completion",
        json=payload,
        stream=payload["stream"],
        timeout=(5, 180) # (connect_timeout, read_timeout)
    )


def get_chat_completion_response(messages: list, options: dict = None) -> requests.Response:
    if options is None:
        options = {}
    payload = {
        "messages": messages,
        "stream": options.get("stream", True),
        "temperature": options.get("temperature", 1),
    }
    _apply_extra_options(payload, options)
    logger.info(f"[LLM] POST /v1/chat/completions to {settings.LLAMACPP_URL} | stream={payload['stream']} temp={payload['temperature']} messages={len(messages)}")
    return requests.post(
        f"{settings.LLAMACPP_URL}/v1/chat/completions",
        json=payload,
        stream=payload["stream"],
        timeout=(5, 180) # (connect_timeout, read_timeout)
    )


def _apply_extra_options(payload: dict, options: dict):
    if "max_tokens" in options:
        payload["n_predict"] = options["max_tokens"]
    if "top_p" in options:
        payload["top_p"] = options["top_p"]
    if "presence_penalty" in options:
        payload["presence_penalty"] = options["presence_penalty"]
    if "grammar" in options:
        payload["grammar"] = options["grammar"]
    if "options" in options and isinstance(options["options"], dict):
        payload.update(options["options"])
