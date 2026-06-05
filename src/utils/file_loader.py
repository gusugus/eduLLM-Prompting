from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.parent
RULES_DIR = PROJECT_ROOT / "rules"


def load_text(filename: str) -> str:
    filepath = RULES_DIR / filename
    try:
        return filepath.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""
