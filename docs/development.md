# Desarrollo

## Requisitos

- Python 3.10+
- llama.cpp server corriendo (con soporte para gramáticas GBNF)

## Instalación

```bash
git clone <repo>
cd eduLLM/prompting
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Configuración

Copia `.env` con los valores por defecto o personaliza:

```env
LLAMACPP_URL=http://localhost:8080
USE_CHAT_COMPLETIONS=false
HOST=0.0.0.0
PORT=5000
DEBUG=true
RAG_ENABLED=false
```

## Ejecutar

```bash
python app.py
```

El servidor arranca en `http://0.0.0.0:5000`.

## Modo RAG

Para activar RAG:

1. Asegúrate de que el microservicio RAG esté corriendo (puerto 8085)
2. Setea en `.env`:
   ```env
   RAG_ENABLED=true
   RAG_API_URL=http://localhost:8085
   RAG_MIN_SCORE=0.7
   RAG_API_TOKEN=eyJ...
   ```

## Modo Chat Completions

Si tu servidor llama.cpp expone la API compatible con OpenAI (`/v1/chat/completions`), setea `USE_CHAT_COMPLETIONS=true`.

## Frontend del tutor

```bash
node tutor-web/server.js
# Abre http://localhost:3002
```

El tutor-web siempre envía `materia` para usar el modo tutor con RAG. Envía las preguntas erradas como `preguntas` (cada una se consulta al RAG por separado).

## Frontend del profesor (generar quizzes)

```bash
node professor-web/server.js
# Abre http://localhost:3003
```

Envía el evento `professor:generateQuiz` con cantidad, temas e instrucciones. El servidor aplica gramática GBNF y devuelve el JSON estructurado.

## Logs

Los logs se muestran en consola (nivel DEBUG) y se rotan en `logs/prompting.log` (nivel INFO, 10 MB por archivo). Puntos clave con logs:
- `[RAG]` — consulta al RAG API, score, filtro, cache
- `[TUTOR]` — modo (tutor/general), query al RAG, prompt enviado, chunks
- `[LLM]` — petición HTTP a llama.cpp
- `[QUIZ]` — generación de quizzes
- `[PROFESSOR]` — generación desde frontend profesor
