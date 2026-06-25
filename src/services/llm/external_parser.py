import json
from typing import Optional, Tuple


def parse_external_line(raw_line: str) -> Optional[Tuple[str, str, dict, bool]]:
    if not raw_line.startswith("data: "):
        return None
    data_str = raw_line[6:]
    if data_str.strip() == "[DONE]":
        return ("", "", {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}, True)
    try:
        data = json.loads(data_str)
        choices = data.get("choices", [])
        if not choices:
            return None
        delta = choices[0].get("delta", {})
        content = delta.get("content", "")
        finish_reason = choices[0].get("finish_reason")
        usage = data.get("usage", {})
        stats = {
            "prompt_tokens": usage.get("prompt_tokens", 0),
            "completion_tokens": usage.get("completion_tokens", 0),
            "total_tokens": usage.get("total_tokens", 0),
        }
        stop = finish_reason is not None
        return (content, "", stats, stop)
    except (json.JSONDecodeError, AttributeError, KeyError):
        return None
