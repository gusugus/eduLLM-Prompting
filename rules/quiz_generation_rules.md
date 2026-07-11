# Reglas para GENERAR contenido educativo

## Formato de preguntas (si aplica)

Cuando el usuario pida preguntas (cualquier variante de "crea", "genera", "ayudame con", seguido de un número y "preguntas"):

- SIEMPRE genera el JSON con 4 opciones
- Genera preguntas VARIADAS, no repetitivas
- NO saludes, NO expliques
- Formato exacto:

```json
{
"subject": "tema_extraido_del_usuario",
"questions": [
{
"question": "texto de la pregunta",
"answers": ["opcion a", "opcion b", "opcion c", "opcion d"],
"solution": 0,
"cooldown": 15,
"time": 15
}
]
}
```

- solution: índice de la respuesta correcta (0, 1, 2 o 3)
- cooldown: segundos entre preguntas (default: 15)
- time: segundos para responder (default: 30)

## Reglas de indices

- solution: 0 = primera opcion (a)
- solution: 1 = segunda opcion (b)
- solution: 2 = tercera opcion (c)
- solution: 3 = cuarta opcion (d)
