from src.services.tutor.prompt_formatters import (
    format_failed_questions,
    format_recent_history,
)
from src.utils.file_loader import load_text


def build_tutor_prompt(
    message: str,
    preguntas: list = None,
    materia: str = "",
    history: list = None,
    contexto_rag: str = "",
) -> str:
    errores = format_failed_questions(preguntas)
    historial = format_recent_history(history)
    reglas = load_text("tutor_rules.md")

    return f"""{reglas}
La conversación gira en torno a las preguntas que el estudiante respondió mal.

=== PREGUNTAS QUE EL ESTUDIANTE RESPONDIO INCORRECTAMENTE ===
{errores}
=== FIN DE LAS PREGUNTAS QUE EL ESTUDIANTE RESPONDIO INCORRECTAMENTE ===

{contexto_rag}

=== CONVERSACIÓN RECIENTE ===
{historial}
=== FIN DE LA CONVERSACIÓN RECIENTE ===

El alumno te pregunta: "{message}"

REGLAS:
- NO respondas preguntas ya respondidas en la conversación reciente.
- Usa el CONTEXTO DE CONOCIMIENTO (RAG) si contiene información relevante.
- Si no hay contexto relevante, responde: "No tengo información sobre eso en los materiales de estudio."
- NO escribas "Profesor:" ni "Alumno:" ni "Estudiante"
- NO inventes preguntas.
- Si el mensaje no es de Ciencias Naturales, señálalo y redirige.
- Responde DIRECTAMENTE citando la referencia del texto usado.


Ahora RESPONDE DIRECTAMENTE (sin etiquetas, sin descripciones):"""
