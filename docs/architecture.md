# Arquitectura

## Flujo de datos

### Tutor (chat sobre preguntas erradas)

```
Cliente (tutor-web)        Servidor                    RAG API              llama.cpp
   │                         │                          │                     │
   │── tutor:ask ──────────►│                          │                     │
   │  (preguntas + msg)     │── POST /api/rag/query ──►│                     │
   │                         │  (pregunta + rpta c/u)  │                     │
   │                         │◄── documentos + score ──│                     │
   │                         │  (filtro > MIN_SCORE)   │                     │
   │                         │── POST /completion ──────│───────────────────►│
   │                         │  (prompt + contexto RAG)│                     │
   │                         │◄── stream ──────────────│────────────────────│
   │◄── tutor:chunk ────────│                          │                     │
   │◄── tutor:completed ────│                          │                     │
```

### Generación de quizzes (profesor)

```
Cliente (professor-web)    Servidor                       llama.cpp
   │                         │                              │
   │── professor:generateQuiz│                              │
   │  (cantidad, temas, obs) │                              │
   │                         │── build quiz prompt ───     │
   │                         │── apply GBNF grammar ───    │
   │                         │── POST /completion ──────► │
   │                         │                              │
   │                         │◄── JSON estructurado ──────│
   │◄── professor:quizGenerated                            │
```

### RAG (Retrieval Augmented Generation)

El módulo RAG (`services/rag/context_retriever.py`):
- Consulta `POST /api/rag/query` con `Authorization: Bearer <token>`
- Cachea resultados por texto de consulta (memoria)
- Filtra documentos con `score >= RAG_MIN_SCORE` (default 0.7)
- Extrae solo el campo `document` de cada resultado

## Módulos clave

### `services/llm/llamacpp_client.py`
Cliente HTTP que se comunica con el servidor llama.cpp. Soporta dos modos:
- `/completion` — API legacy de llama.cpp (stream + thinking)
- `/v1/chat/completions` — API compatible con OpenAI

### `services/grammar/quiz_generator.py`
Genera quizzes estructurados usando gramáticas GBNF. El prompt se construye con `quiz_prompt_builder.py` y se fuerza el formato JSON mediante las gramáticas en `rules/`.

### `services/rag/`
Cliente HTTP que consulta el microservicio RAG externo (FastAPI + Qdrant). Se activa con `RAG_ENABLED=true`. El endpoint usado es `POST /api/rag/query`. Incluye:
- Cache en memoria por texto de consulta
- Filtro por score de similitud (`RAG_MIN_SCORE`)
- Autenticación via Bearer token (`RAG_API_TOKEN`)
- Función `get_context_for_questions()` para consultar múltiples preguntas

### `services/tutor/chat_orchestrator.py`
Orquestador principal que:
1. Si hay `preguntas` → consulta RAG para cada pregunta (texto + respuesta correcta por separado) y construye contexto combinado
2. Si hay `preguntas`, `materia` o `history` → modo **tutor** (refuerzo escolar)
3. Si no → modo **general** (respuesta libre con reglas de `agents_cpp.md`)

### `api/socket_handler.py`
Maneja todos los eventos Socket.IO. Cada conexión puede tener una sesión identificada por `sessionId`. Las respuestas se emiten como chunks via `tutor:chunk`.
