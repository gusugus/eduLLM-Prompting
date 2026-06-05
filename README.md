# eduLLM - Prompting

Sistema de tutoría educativa basado en LLM con soporte para generación de quizzes, RAG y comunicación en tiempo real vía WebSockets.

## Arquitectura

```
┌─────────────┐     WebSocket      ┌──────────────────────────────────────┐
│  Cliente     │ ◄──────────────► │  Flask + SocketIO                     │
│  (Frontend)  │                   │                                      │
└─────────────┘                   │  ┌─ api/health_routes.py             │
                                  │  └─ api/socket_handler.py            │
                                  │                                      │
                                  │  ┌─ services/tutor/                  │
                                  │  │  └─ chat_orchestrator.py          │
                                  │  ├─ services/grammar/                │
                                  │  │  └─ quiz_generator.py             │
                                  │  ├─ services/rag/                    │
                                  │  │  └─ context_retriever.py          │
                                  │  └─ services/llm/                    │
                                  │     └─ llamacpp_client.py            │
                                  │                                      │
                                  │                         │
                                  │ HTTP                     │ HTTP
                                  ▼                         ▼
                          ┌──────────────────┐   ┌──────────────────────┐
                          │  RAG Microservice │   │  llama.cpp server    │
                          │  (FastAPI+Qdrant) │   │  (http://localhost   │
                           │  :8085            │   │   :8080)             │
                          └──────────────────┘   └──────────────────────┘
```

## Stack

| Componente | Tecnología |
|------------|------------|
| Web framework | Flask 3.0 + Flask-SocketIO |
| Tiempo real | Socket.IO / eventlet |
| LLM backend | llama.cpp (API compatible) |
| Base vectorial | Qdrant (vía microservicio RAG externo) |
| Logging | Loguru |
| Configuración | python-dotenv |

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
| GET | `/health` | Health check del servicio |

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
│   ├── agents_cpp.md
│   ├── json_quiz.gbnf
│   └── quiz_generation.gbnf
├── src/
│   ├── api/                    # Capa de API
│   ├── config/                 # Configuración y logging
│   ├── models/                 # Schemas y DTOs
│   ├── services/
│   │   ├── grammar/            # Generación de quizzes con GBNF
│   │   ├── llm/                # Cliente llama.cpp
│   │   ├── rag/                # Retrieval Augmented Generation
│   │   └── tutor/              # Orquestador del tutor
│   └── utils/                  # Utilidades
├── tutor-web/                  # Frontend web del tutor (HTML+JS)
│   ├── index.html
│   └── server.js
├── professor-web/              # Frontend para generar quizzes
│   ├── index.html
│   └── server.js
└── docs/                       # Documentación
```
