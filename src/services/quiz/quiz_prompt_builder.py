def build_quiz_prompt(params: dict) -> str:
    cantidad = params.get("cantidad", 2)
    nombre = params.get("nombre", "Quiz")
    temas = ", ".join(params.get("temas", []))
    observaciones = params.get("observaciones", "")
    contexto_rag = params.get("contexto_rag", "")
    pedagogia = params.get("pedagogia") or {}

    rag_section = ""
    if contexto_rag:
        rag_section = f"""
Basate en el siguiente material de referencia para generar las preguntas:

{contexto_rag}
"""

    ped_section = _build_pedagogia_section(pedagogia)

    return f"""Eres un experto pedagogo encargado de crear evaluaciones educativas, para estudiantes de Decimo Año de Educacion Basica.
Genera un cuestionario (quiz) en formato JSON:

- Cantidad de preguntas: {cantidad}
- Título del quiz: {nombre}
- Temas a cubrir: {temas}
- Observaciones adicionales: {observaciones}
{ped_section}

=======================
Ejemplo de preguntas
{{
  "questions": [
    {{
      "question": "Según la nomenclatura linneana, ¿cuál de los siguientes enunciados es correcto?",
      "options": [
        "El nombre del género se escribe con inicial minúscula y el epíteto específico con mayúscula. |||| Incorrecta: El género siempre va con mayúscula inicial en la nomenclatura linneana.",
        "El nombre científico se escribe en cursiva, con el género en mayúscula y el epíteto específico en minúscula. |||| Correcta: La nomenclatura linneana exige cursiva, género con mayúscula y epíteto con minúscula.",
        "El epíteto específico puede repetirse en distintos géneros sin restricción. |||| Incorrecta: Aunque puede repetirse, esa no es la regla de escritura que se pregunta aquí.",
        "El nombre científico se escribe sin cursiva y ambas palabras empiezan con mayúscula. |||| Incorrecta: La cursiva es obligatoria y las mayúsculas solo aplican al género."
      ],
      "solutions": [1],
      "time": 20,
      "cooldown": 15
    }}
  ]
}}

{rag_section}

REGLAS:
1. Genera exactamente {cantidad} preguntas de opción múltiple con 4 opciones (A, B, C, D). Solo una debe ser correcta.
2. Si el usuario no indica el numero de opciones de cada pregunta, las preguntas deben tener 2 o 4 opciones.
3. 'solutions' contiene el índice (0-based) de la respuesta correcta.
4. 'cooldown' es el tiempo para que lea cada una de las preguntas (question) y sus opciones de respuestas  (options).
4.1 'timer' es 30 segundos si no se dice lo contrario. 
4.2 'cooldown' de 15 segundos si no se dice lo contrario.
5. Responde solo con el JSON, sin explicaciones.
6. Las preguntas tienen que ser exclusivamente relacionadas con el material de referencia.
7. IMPORTANTE: Dentro de cada string del array 'options', DEBES incluir SÍ o SÍ el texto de la opción, seguido de ' |||| ' (espacio, 4 barras, espacio) y la retroalimentación para el estudiante. La retroalimentación debe JUSTIFICAR porque la opción es correcta o incorrecta.
8. Las preguntas y opciones deben ser adecuadas para jovenes de aproximadamente 12 años.
9. La justificacion no debe tener la palabra correcta o incorrecta, sino Justificacion.
10. No usar demasiado texto al formar las preguntas ni en las opciones ni en las justificaciones.
"""


def _build_pedagogia_section(pedagogia: dict | None) -> str:
    if not pedagogia:
        return ""
    sections = []

    proposito = pedagogia.get("proposito")
    dificultad = pedagogia.get("dificultad")
    redaccion = pedagogia.get("redaccion")
    distractores = pedagogia.get("distractores")

    if proposito:
        map_proposito = {
            "deteccion": (
                "Propósito: Detección de conceptos básicos.\n"
                "Las preguntas deben ser directas y cerradas, ideales para verificar que el alumno leyó y comprende los conceptos fundamentales del material."
            ),
            "razonamiento": (
                "Propósito: Razonamiento y análisis.\n"
                "Las preguntas deben plantear casos donde el alumno tenga que explicar el por qué o detectar errores lógicos. Ideal para evaluar comprensión profunda."
            ),
            "aplicacion": (
                "Propósito: Evaluación práctica / Aplicación.\n"
                "Las preguntas deben plantear situaciones de la vida real donde el alumno deba usar el conocimiento para resolver un problema concreto."
            ),
        }
        sections.append(map_proposito.get(proposito, ""))

    if dificultad:
        map_dificultad = {
            "recordar": (
                "Nivel cognitivo: Recordar.\n"
                "Las preguntas deben centrarse en definiciones, listas, fechas o datos concretos "
                "que el alumno debe recordar textualmente."
            ),
            "comprender": (
                "Nivel cognitivo: Comprender.\n"
                "Las preguntas deben pedir que el alumno explique con sus propias palabras, resuma o interprete conceptos."
            ),
            "aplicar": (
                "Nivel cognitivo: Aplicar / Analizar.\n"
                "Las preguntas deben requerir resolver casos, comparar, contrastar o encontrar fallos en un razonamiento."
            ),
            "crear": (
                "Nivel cognitivo: Crear / Evaluar.\n"
                "Las preguntas deben desafiar al alumno a diseñar una solución, juzgar una estrategia o evaluar un resultado."
            ),
        }
        sections.append(map_dificultad.get(dificultad, ""))

    if redaccion:
        map_redaccion = {
            "formal": (
                "Estilo de redacción: Formal / Examen tradicional.\n"
                "Usa un tono serio y académico, como en un examen tradicional."
            ),
            "gamificado": (
                "Estilo de redacción: Desafiante / Gamificado.\n"
                "Usa un tono de reto, tipo '¿Serás capaz de...?' o 'Resuelve este misterio...'."
            ),
            "mundo-real": (
                "Estilo de redacción: Contexto del mundo real.\n"
                "Las preguntas deben incluir datos reales, noticias o situaciones cotidianas para conectar el contenido con la experiencia del alumno."
            ),
        }
        sections.append(map_redaccion.get(redaccion, ""))

    if distractores:
        map_distractores = {
            "logicos": (
                "Enfoque de distractores: Lógicos.\n"
                "Genera respuestas incorrectas que sean casi correctas, pero con un fallo sutil de razonamiento: confundir causa con efecto, olvidar una condición, aplicar una "
                "fórmula al revés, etc. Cada opción incorrecta debe ser una trampa pedagógica que un estudiante podría elegir si no domina el tema."
            ),
            "conceptuales": (
                "Enfoque de distractores: Conceptuales.\n"
                "Genera respuestas incorrectas que reflejen confusiones comunes entre conceptos parecidos. Cada distractor debe representar un error conceptual típico."
            ),
            "aleatorios": (
                "Enfoque de distractores: Aleatorios.\n"
                "Las opciones incorrectas pueden ser claramente absurdas o descartables. Válido para evaluación muy básica o niveles iniciales."
            ),
        }
        sections.append(map_distractores.get(distractores, ""))

    if not sections:
        return ""

    return "\n\nESTILO PEDAGÓGICO:\n" + "\n\n".join(sections)
