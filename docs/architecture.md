# Arquitectura

## Flujo de datos

### Tutor (chat sobre preguntas erradas)

```
Cliente (tutor-web)        Servidor                    RAG API              llama.cpp
   │                         │                          │                     │
   │── tutor:ask ───────────►│                          │                     │
   │  (preguntas + msg)      │── POST /api/rag/query ──►│                     │
   │                         │  (pregunta + rpta c/u)   │                     │
   │                         │◄── documentos + score ───│                     │
   │                         │  (filtro > MIN_SCORE)    │                     │
   │                         │── POST /completion ──────│────────────────────►│
   │                         │  (prompt + contexto RAG) │                     │
   │                         │◄── stream ────────────── │─────────────────────│
   │◄── tutor:chunk ────────│                           │                     │
   │◄── tutor:completed ────│                           │                     │
```

### Generación de quizzes (REST)

```
Cliente (quizz-web)        Servidor (Flask)          RAG API              LLM
   │                          │                        │                  (llama.cpp
   │── POST /api/generate-quiz│                        │              o external)
   │  (cantidad, nombre,      │                        │                     │
   │   temas, observaciones)  │                        │                     │
   │                          │── POST /api/rag/       │                     │
   │                          │   query-by-subtema ────►│                     │
   │                          │   (subtemas)           │  (o query-by-       │
   │                          │◄── documentos ─────────│   tema-and-subtema) │
   │                          │   (agrupados por       │                     │
   │                          │    subtema)            │                     │
   │                          │── build quiz prompt ───│─────────────────────│
   │                          │   (con contexto RAG)   │                     │
   │                          │── apply GBNF grammar ───│─────────────────────│
   │                          │── POST /completion ────│─────────────────────►│
   │                          │  (o /v1/chat/          │                     │
   │                          │   completions)         │                     │
   │                          │◄── JSON estructurado ────────────────────────│
   │◄── {"quiz": ...} ────────│                        │                     │
```

### RAG (Retrieval Augmented Generation)

El módulo RAG (`services/rag/context_retriever.py`):
- Consulta `POST /api/rag/query` con `Authorization: Bearer <token>`
- El token se extrae de la cookie `jwtToken` de cada request (`request.jwt_token`) o cae a `RAG_API_TOKEN` de settings
- Cachea resultados por texto de consulta (memoria)
- Filtra documentos con `score >= RAG_MIN_SCORE` (default 0.7)
- Extrae solo el campo `document` de cada resultado

## Módulos clave

### `services/llm/`
`llm_client.py` funciona como dispatcher: si `EXTERNAL_FLAG_LLM=true` deriva a `external_client.py`, sino a `llamacpp_client.py`.

**`llamacpp_client.py`** — Cliente HTTP para llama.cpp:
- `/completion` — API legacy (stream + thinking + grammar GBNF)
- `/v1/chat/completions` — API compatible con OpenAI

**`external_client.py`** — Cliente HTTP para cualquier API compatible con OpenAI:
- Usa `EXTERNAL_URL_LLM`, `EXTERNAL_APIKEY_LLM`, `EXTERNAL_MODEL_LLM`
- Normaliza la respuesta al formato interno via `_NormalizedResponse`
- No soporta gramáticas GBNF (el LLM externo debe seguir instrucciones por prompt)

### `services/quiz/quiz_generator.py`
Genera quizzes estructurados usando gramáticas GBNF. Antes de construir el prompt, consulta RAG via `get_context_by_tema_subtema()` con el tema y subtemas seleccionados. El prompt se construye con `quiz_prompt_builder.py` (incluyendo el contexto RAG) y se fuerza el formato JSON mediante las gramáticas en `rules/`.

### `services/rag/`
Cliente HTTP que consulta el microservicio RAG externo (FastAPI + Qdrant). Se activa con `RAG_ENABLED=true`. Incluye:
- Cache en memoria por texto de consulta
- Filtro por score de similitud (`RAG_MIN_SCORE`)
- Autenticación via Bearer token — prioriza el JWT de la cookie (`request.jwt_token`), fallback a `RAG_API_TOKEN` de settings
- `get_context_for_prompt()` — consulta `POST /api/rag/query` para un texto libre (chat general)
- `get_context_for_questions()` — consulta `POST /api/rag/query` para cada pregunta fallida (tutor)
- `get_context_by_tema_subtema()` — consulta `POST /api/rag/query-by-tema-and-subtema` con tema + subtemas
- `get_context_by_subtema()` — consulta `POST /api/rag/query-by-subtema` solo con subtemas (usado en quiz generation actual)

### `services/tutor/chat_orchestrator.py`
Orquestador principal que:
1. Si hay `preguntas` → consulta RAG para cada pregunta (texto + respuesta correcta por separado) y construye contexto combinado
2. Si hay `preguntas`, `materia` o `history` → modo **tutor** (refuerzo escolar, con reglas de `tutor_rules.md`)
3. Si no → modo **general** (respuesta libre con reglas de `general_rules.md` + `quiz_generation_rules.md`)

### `api/socket_handler.py`
Maneja todos los eventos Socket.IO. Cada conexión puede tener una sesión identificada por `sessionId`. Las respuestas se emiten como chunks via `tutor:chunk`.

### `api/frontend_routes.py`
Sirve los frontends estáticos y proxies:
- `GET /` → `{"service": "ms-prompting", "status": "ok"}`
- `GET /tutor` → `tutor-web/index.html` (chat Socket.IO)
- `GET /api/temas` → proxy server-to-server al RAG API (con Bearer token) para obtener temas curriculares

### `api/quiz/routes.py`
Sirve el frontend de quizzes y el endpoint REST de generación:
- `GET /quiz` y `GET /api/quiz` → `quizz-web/index.html`
- `POST /api/generate-quiz` y `POST /api/quiz/generate` → genera cuestionario vía LLM + GBNF
