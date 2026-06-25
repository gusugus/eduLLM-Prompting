# eduLLM - Prompting

Sistema de tutoría educativa basado en LLM con soporte para generación de quizzes, RAG y comunicación en tiempo real vía WebSockets.

## Arquitectura

```
┌─────────────┐  WebSocket     ┌──────────────────────────────────────────┐
│  tutor-web   │ ◄───────────► │  Flask + SocketIO  (app.py)             │
│  (index.html)│               │                                          │
└─────────────┘               │  ├─ api/health_routes.py                │
                              │  ├─ api/socket_handler.py               │
┌─────────────┐  HTTP/REST    │  ├─ api/frontend_routes.py              │
│  quizz-web   │ ◄───────────► │  ├─ api/quiz/ (routes.py + __init__)   │
│  (index.html)│               │  │                                      │
└─────────────┘               │  ├─ services/tutor/                     │
                              │  │  ├─ chat_orchestrator.py             │
                              │  │  ├─ prompt_builder.py                │
                              │  │  └─ prompt_formatters.py             │
                              │  ├─ services/quiz/                      │
                              │  │  ├─ quiz_generator.py                │
                              │  │  ├─ quiz_prompt_builder.py           │
                              │  │  └─ quiz_grammar.py                  │
                              │  ├─ services/rag/                       │
                              │  │  └─ context_retriever.py             │
                              │  ├─ services/retroalimentacion/         │
                              │  │  └─ retroalimentacion_service.py     │
                              │  └─ services/llm/                       │
                              │     ├─ llm_client.py  (dispatcher)      │
                              │     ├─ llamacpp_client.py               │
                              │     ├─ external_client.py  (OpenAI)     │
                              │     ├─ response_parser.py               │
                              │     └─ external_parser.py               │
                              │                         │               │
                              │    ┌─────────────────────────────────┐  │
                              │    │  database/                      │  │
                              │    │  ├─ connection.py               │  │
                              │    │  ├─ models/retroalimentacion.py │  │
                              │    │  └─ repositories/               │  │
                              │    │     └─ retroalimentacion_repo   │  │
                              │    └─────────────────────────────────┘  │
                              │                         │               │
                              ▼                         ▼               │
                      ┌──────────────────┐   ┌──────────────────────┐   │
                      │  PostgreSQL       │   │  llama.cpp / OpenAI  │   │
                      │  (tbl_t_retroali- │   │  LLM backend         │   │
                      │   mentacion_llm)  │   │  :8080               │   │
                      └──────────────────┘   └──────────────────────┘   │
                      ┌──────────────────┐                              │
                      │  RAG Microservice │                              │
                      │  (FastAPI+Qdrant) │                              │
                      │  :8085            │                              │
                      └──────────────────┘                              │
```

## Stack

| Componente | Tecnología |
|------------|------------|
| Web framework | Flask 3.0 + Flask-SocketIO |
| Tiempo real | Socket.IO / gevent |
| LLM backend | llama.cpp (default) u OpenAI-compatible (EXTERNAL_FLAG_LLM) |
| Base vectorial | Qdrant (vía microservicio RAG externo) |
| Logging | Loguru |
| Configuración | python-dotenv |
| Contenedor | Docker + docker-compose |

## Inicio rápido

```bash
pip install -r requirements.txt
# Asegúrate de tener llama.cpp corriendo en http://localhost:8080
python app.py
```

## Variables de entorno

Ver [docs/configuration.md](docs/configuration.md).

## Endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/` | Estado del servicio |
| GET | `/health` | Health check |
| GET | `/tutor` | Frontend del tutor (chat vía Socket.IO) |
| GET | `/quiz` | Frontend generación de quizzes |
| GET | `/api/quiz` | Frontend generación (alias de /quiz) |
| GET | `/api/temas` | Proxy → RAG API: obtiene temas y subtemas |
| POST | `/api/generate-quiz` | Genera un cuestionario vía LLM + GBNF |
| POST | `/api/quiz/generate` | Alias de /api/generate-quiz |

## Eventos WebSocket

| Evento | Dirección | Descripción |
|--------|-----------|-------------|
| `connect` | Cliente → Servidor | Conexión establecida |
| `disconnect` | Cliente → Servidor | Desconexión |
| `tutor:ask` | Cliente → Servidor | Enviar mensaje al tutor |
| `tutor:chunk` | Servidor → Cliente | Fragmento de respuesta |
| `tutor:completed` | Servidor → Cliente | Respuesta completa |
| `tutor:error` | Servidor → Cliente | Error en la respuesta |
| `tutor:getFailedQuestions` | Cliente → Servidor | Solicitar preguntas fallidas |
| `professor:generateQuiz` | Cliente → Servidor | Generar quiz con parámetros |
| `professor:quizGenerated` | Servidor → Cliente | Quiz generado (JSON) |
| `professor:error` | Servidor → Cliente | Error en generación de quiz |

## Estructura del proyecto

```
.
├── app.py                      # Punto de entrada
├── requirements.txt
├── .env                        # Configuración
├── rules/                      # Reglas y gramáticas GBNF
│   ├── general_rules.md        # Reglas de comportamiento general
│   ├── tutor_rules.md          # Reglas del tutor de refuerzo escolar
│   ├── quiz_generation_rules.md # Reglas para generar preguntas (JSON)
│   └── quiz_generation.gbnf    # Gramática GBNF para forzar JSON del quiz
├── src/
│   ├── api/                    # Capa de API
│   │   ├── health_routes.py    # Health check
│   │   ├── frontend_routes.py  # Frontends estáticos + proxy /api/temas
│   │   ├── socket_handler.py   # Eventos Socket.IO (tutor, quiz)
│   │   └── quiz/
│   │       ├── __init__.py     # Blueprint quiz
│   │       └── routes.py       # GET /quiz, POST /api/generate-quiz
│   ├── config/                 # Configuración y logging
│   │   ├── settings.py         # Variables de entorno
│   │   └── logger.py           # Loguru
│   ├── models/
│   │   └── schemas.py          # Dataclasses
│   ├── database/               # Capa de base de datos
│   │   ├── connection.py       # Pool de conexiones SQLAlchemy
│   │   ├── models/
│   │   │   └── retroalimentacion.py  # Modelo tbl_t_retroalimentacion_llm
│   │   └── repositories/
│   │       └── retroalimentacion_repository.py
│   ├── services/
│   │   ├── quiz/               # Generación de quizzes con GBNF
│   │   │   ├── quiz_generator.py
│   │   │   ├── quiz_prompt_builder.py
│   │   │   └── quiz_grammar.py
│   │   ├── llm/                # Clientes LLM
│   │   │   ├── llm_client.py   # Dispatcher (llamacpp vs external)
│   │   │   ├── llamacpp_client.py
│   │   │   ├── external_client.py  # OpenAI-compatible
│   │   │   ├── response_parser.py
│   │   │   └── external_parser.py
│   │   ├── rag/                # Retrieval Augmented Generation
│   │   │   └── context_retriever.py
│   │   ├── retroalimentacion/
│   │   │   └── retroalimentacion_service.py  # Guarda respuestas LLM
│   │   └── tutor/              # Orquestador del tutor
│   │       ├── chat_orchestrator.py
│   │       ├── prompt_builder.py
│   │       └── prompt_formatters.py
│   └── utils/
│       ├── file_loader.py      # Carga reglas desde rules/
│       └── exceptions.py       # Excepciones personalizadas
├── tutor-web/                  # Frontend web del tutor
│   ├── index.html
│   └── server.js               # Servidor Node.js alternativo
├── quizz-web/                  # Frontend generación de quizzes
│   ├── index.html
│   ├── server.js               # Servidor Node.js alternativo
│   └── README.md
├── docs/                       # Documentación
├── Dockerfile
├── docker-compose.yml
└── rules/
    ├── general_rules.md
    ├── tutor_rules.md
    ├── quiz_generation_rules.md
    └── quiz_generation.gbnf
```
