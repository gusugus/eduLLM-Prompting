# Configuración

## Variables de entorno

| Variable | Default | Descripción |
|----------|---------|-------------|
| `LLAMACPP_URL` | `http://localhost:8080` | URL del servidor llama.cpp |
| `USE_CHAT_COMPLETIONS` | `false` | Usar API `/v1/chat/completions` en lugar de `/completion` |
| `HOST` | `0.0.0.0` | Host del servidor Flask |
| `PORT` | `5000` | Puerto del servidor Flask |
| `DEBUG` | `true` | Modo debug de Flask |
| `SECRET_KEY` | `prompting-secret-key` | Secret key de Flask |
| `RAG_ENABLED` | `false` | Activar búsqueda en base vectorial |
| `RAG_API_URL` | `http://localhost:8085` | URL del microservicio RAG |
| `RAG_MIN_SCORE` | `0.7` | Score mínimo de similitud (cosine) para incluir un documento |
| `RAG_API_TOKEN` | `""` | Token Bearer para autenticarse en el RAG API |

## Gramáticas GBNF

- **`rules/json_quiz.gbnf`** — Gramática simple para quizzes (4 opciones, 1 respuesta).
- **`rules/quiz_generation.gbnf`** — Gramática extendida con soporte para imágenes y múltiples respuestas correctas.

Ambas forzan al LLM a generar JSON válido con la estructura esperada.

## Reglas del agente

`rules/agents_cpp.md` contiene las reglas de comportamiento para el modo general (sin preguntas/materia). Incluye instrucciones sobre:
- No incluir razonamiento interno en la respuesta
- Formato JSON para quizzes (solo cuando el usuario lo pide explícitamente)
- Respuesta en español

## CORS y WebSocket

El servidor Flask usa `eventlet.monkey_patch()` para compatibilidad asíncrona. Socket.IO está configurado con `cors_allowed_origins="*"`.
