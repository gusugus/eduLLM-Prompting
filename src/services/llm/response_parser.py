import json
from typing import Optional, Tuple


def parse_llamacpp_line(raw_line: str) -> Optional[Tuple[str, str, dict, bool]]:
    if not raw_line.startswith("data:"):
        return None
    try:
        data = json.loads(raw_line.replace("data:", "").strip())
        prompt_tokens = data.get("tokens_evaluated", 0)
        completion_tokens = data.get("tokens_predicted", 0)
        stats = {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
        }
        return (
            data.get("content", ""),
            data.get("thought", ""),
            stats,
            data.get("stop", False),
        )
    except (json.JSONDecodeError, AttributeError):
        return None
