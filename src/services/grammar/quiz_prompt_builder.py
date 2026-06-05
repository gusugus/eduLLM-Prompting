def build_quiz_prompt(params: dict) -> str:
    cantidad = params.get("cantidad", 2)
    nombre = params.get("nombre", "Quiz")
    temas = ", ".join(params.get("temas", []))
    observaciones = params.get("observaciones", "")

    return f"""Eres un experto pedagogo encargado de crear evaluaciones educativas.
Genera un cuestionario (quiz) en formato JSON:

- Cantidad de preguntas: {cantidad}
- Título del quiz: {nombre}
- Temas a cubrir: {temas}
- Observaciones: {observaciones}

REGLAS:
1. Genera exactamente {cantidad} preguntas.
2. Cada pregunta debe tener 2 o 4 opciones.
3. 'solutions' contiene índices (0-based) de respuestas correctas.
4. 'cooldown': 5, 'time': 20 por defecto.
5. Responde solo con el JSON, sin explicaciones.

Genera el quiz sobre {nombre}:"""
