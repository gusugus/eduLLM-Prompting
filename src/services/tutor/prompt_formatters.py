from src.utils.file_loader import load_text


def format_failed_questions(preguntas: list) -> str:
    if not preguntas:
        return "No hay errores previos."
    texto = ""
    for q in preguntas:
        q_text = q.get("question", "...")
        ans = q.get("studentAnswer") or q.get("playerAnswer") or "No respondió"
        correct = q.get("correctAnswer")[0] or "..."
        texto += f"- {q_text}\n  Respuesta Estudiante: {ans}. \nRespuesta Correcta: {correct}\n"
    return texto


def format_recent_history(history: list) -> str:
    if not history:
        return ""
    texto = "Esta es la conversación inmediatamente anterior:\n"
    for msg in history[-2:]:
        role = "Preguntaste" if msg["role"] == "user" else "Te respondí"
        texto += f"{role}: {msg['content']}\n"
    return texto


def build_questions_prompt(message: str, contexto_rag: str = "") -> str:
    general = load_text("general_rules.md")
    quiz_gen = load_text("quiz_generation_rules.md")
    rules = general
    if quiz_gen:
        rules += "\n\n" + quiz_gen
    if not rules:
        return message
    return contexto_rag + f"{rules}\n\nUsuario:\n{message}"
