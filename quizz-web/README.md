# Quizz Web

Frontend para generación de cuestionarios servido desde Flask.

## Acceso

```bash
python app.py
# Abre http://localhost:5000/quiz
```

## ¿Cómo funciona?

Al cargar la página, el navegador pide los temas vía `GET /api/temas`. Flask proxy server-to-server al RAG API con el Bearer token, evitando CORS.

```
Navegador                    Flask (ms-prompting)         RAG API
   │                              │                          │
   │── GET /api/temas ──────────►│                          │
   │                              │── GET /api/rag/temas ──►│
   │                              │   (con Bearer token)    │
   │                              │◄── JSON ───────────────│
   │◄── JSON ───────────────────│                          │
```

Al hacer clic en GENERAR CUESTIONARIO, envía `POST /api/generate-quiz` al mismo Flask, que:
1. Consulta RAG (`query-by-tema-and-subtema`) con el tema + subtemas
2. Inyecta los documentos en el prompt del LLM
3. Aplica gramática GBNF y envía a llama.cpp
4. Devuelve el JSON estructurado

## Variables de entorno

| Variable | Default | Descripción |
|---|---|---|
| `RAG_API_URL` | `http://localhost:8085` | URL base del microservicio RAG |
| `RAG_API_TOKEN` | *(token)* | Token Bearer para autenticarse en el RAG API |
