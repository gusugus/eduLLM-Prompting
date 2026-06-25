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
| `AUTH_COOKIE_NAME` | `jwtToken` | Nombre de la cookie HTTP-only con el JWT |
| `EXTERNAL_FLAG_LLM` | `false` | Usar LLM externo (OpenAI-compatible) en lugar de llama.cpp |
| `EXTERNAL_URL_LLM` | *(none)* | URL base del LLM externo (ej: `https://api.openai.com/v1/chat/completions`) |
| `EXTERNAL_APIKEY_LLM` | *(none)* | API key del LLM externo |
| `EXTERNAL_MODEL_LLM` | *(none)* | Nombre del modelo externo (ej: `gpt-4o-mini`) |
| `DATABASE_URL` | *(none)* | URL de conexión PostgreSQL (ej: `postgresql://user:pass@host:5432/edu_llm`). Si está vacía, la persistencia de retroalimentación se desactiva |
| `LLM_MODEL_NAME` | `llama.cpp` | Nombre del modelo local para registrar en `tbl_t_retroalimentacion_llm.modelo_usado` |

## Gramáticas GBNF

- **`rules/quiz_generation.gbnf`** — Gramática que fuerza al LLM a generar JSON válido con la estructura del quiz (soporta imágenes y múltiples respuestas correctas). Solo aplica con llama.cpp (no soportado en LLM externo).

## Reglas del agente

| Archivo | Modo | Contenido |
|---------|------|-----------|
| `rules/general_rules.md` | General (sin preguntas/materia) | No incluir razonamiento, responder en español, sin etiquetas |
| `rules/tutor_rules.md` | Tutor (refuerzo escolar) | Rol de tutor de Ciencias Naturales, uso de RAG, restricciones de tema |
| `rules/quiz_generation_rules.md` | General (cuando pide preguntas) | Formato JSON para quizzes: 4 opciones, índices, estructura exacta |

## CORS y WebSocket

El servidor Flask usa `gevent.monkey.patch_all()` para compatibilidad asíncrona. Socket.IO está configurado con `cors_allowed_origins="*"`.
