from src.utils.file_loader import load_text


def load_rules() -> str:
    return load_text("agents_cpp.md")
