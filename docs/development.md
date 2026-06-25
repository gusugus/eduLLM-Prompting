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

## Frontend generación de quizzes

### Por defecto (Flask proxy)

```bash
python app.py
# Abre http://localhost:5000/quiz
```

El frontend se sirve desde Flask (`GET /quiz` → `quizz-web/index.html`). Los temas se obtienen vía `GET /api/temas` (proxy Flask → RAG API). Al enviar, hace `POST /api/profesor/cuestionarios` al mismo Flask.

El endpoint recibe `profesor_id` y `materia_id` (opcionales) como parte del body. Si se proveen, tras generar las preguntas con IA, se llama a `POST /api/profesor/cuestionarios` del microservicio Profesor-Back (`PROFESOR_API_URL`) para persistir el cuestionario.

Se pueden pasar `profesor_id` y `materia_id` vía query params en la URL: `http://localhost:5000/quiz?profesor_id=5&materia_id=3`.

### Con servidor Node.js alternativo

```bash
node quizz-web/server.js
# Abre http://localhost:3004
```

El `server.js` embebe un proxy que llama al RAG API (`/api/rag/temas`) del lado del servidor y redirige `/api/generate-quiz`. Ver `quizz-web/README.md` para más detalle.

**Nota:** El servidor Node.js solo redirige `/api/generate-quiz` y `/api/temas`. Para usar la ruta `/api/profesor/cuestionarios`, usar el servidor Flask en puerto 5000 o actualizar `server.js`.

## LLM externo (OpenAI-compatible)

Para usar un LLM externo en lugar de llama.cpp, setea en `.env`:

```env
EXTERNAL_FLAG_LLM=true
EXTERNAL_URL_LLM=https://api.openai.com/v1/chat/completions
EXTERNAL_APIKEY_LLM=sk-...
EXTERNAL_MODEL_LLM=gpt-4o-mini
```

El dispatcher en `services/llm/llm_client.py` deriva automáticamente al cliente externo. Nota: las gramáticas GBNF no se aplican con LLM externo.

## Logs

Los logs se muestran en consola (nivel DEBUG) y se rotan en `logs/prompting.log` (nivel INFO, 10 MB por archivo). Puntos clave con logs:
- `[RAG]` — consulta al RAG API, score, filtro, cache
- `[TUTOR]` — modo (tutor/general), query al RAG, prompt enviado, chunks
- `[LLM]` — petición HTTP a llama.cpp
- `[QUIZ]` — generación de quizzes
- `[PROFESSOR]` — generación desde frontend profesor
