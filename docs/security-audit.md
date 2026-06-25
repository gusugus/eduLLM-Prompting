# Auditoría de Seguridad

> Revisión del código fuente del repositorio `prompting` al 2026-06-15.
> **Contexto:** Microservicio detrás de gateway Java que valida JWT. Los frontends (`tutor-web`, `quizz-web`) se sirven desde Flask y conectan directo vía Socket.IO o REST.

---

## Resumen

| Severidad | Cantidad |
|-----------|----------|
| ALTO      | 4 |
| MEDIO     | 6 |
| BAJO      | 4 |
| **Total** | **14** |

---

## Contexto del microservicio

Este servicio NO es responsable de:
- Validar JWT (lo hace el gateway Java aguas arriba)
- Restringir CORS (lo hace el gateway; para desarrollo local se necesita `*`)
- Autenticar usuarios (sesiones manejadas por el gateway)

Lo que SÍ es responsabilidad de este servicio:
- Proteger el LLM de prompt injection
- Validar entrada de datos (tamaño, tipo, estructura)
- No exponer datos sensibles en logs ni errores
- No saturarse por entrada maliciosa (DoS)

---

## ALTO

### H-01 — Sin validación de entrada (Prompt injection)

**Archivos:** `src/api/socket_handler.py:25-28`, `src/api/quiz/routes.py:22-26`, `src/services/quiz/quiz_prompt_builder.py:2-6`

```python
message = data.get("message", "")                    # sin límite de tamaño
observaciones = data.get("observaciones", "")         # sin sanitizar
history = data.get("history", [])                     # sin validar estructura
preguntas = data.get("preguntas")                     # sin validar tipo/estructura
```

Ningún campo de texto libre que se inyecta en el prompt del LLM tiene:
- Límite de caracteres
- Sanitización contra prompt injection
- Validación de tipo/estructura

**Vector de ataque:**
- `message` en `tutor:ask` → va directo al prompt del tutor (`prompt_builder.py:32`)
- `observaciones` en `POST /api/generate-quiz` → va directo al prompt del quiz (`quiz_prompt_builder.py:22`)
- `history` → se formatea y se inyecta en el prompt del tutor (`prompt_formatters.py:20-22`)

**Impacto:** Un estudiante (autenticado por gateway) puede inyectar instrucciones que cambien el comportamiento del LLM, extraer información, o redirigir el contexto del tutor.

**Mitigación:** Implementar PromptGuard (ver `docs/prompt-guard-design.md`). Mínimo viable: límite de caracteres + filtro de patrones conocidos multi-idioma.

---

### H-02 — Prompts completos logueados (fuga de datos)

**Archivos:** `src/services/tutor/chat_orchestrator.py:46`, `src/services/quiz/quiz_generator.py:17`

```python
logger.debug(f"[TUTOR] PROMPT SENT TO LLM: {prompt}\n")
logger.info(f"[QUIZ] Prompt:\n{prompt}")
```

Los prompts contienen: contexto RAG completo (documentos educativos), historial de chat, preguntas erradas del estudiante, y observaciones.

**Impacto:** Fuga del contenido educativo del RAG y de datos de estudiantes en los logs. Si logs se agregan a un sistema centralizado, cualquier operador con acceso puede leerlos.

**Mitigación:** Truncar a primeros N caracteres o loguear solo metadata (largo, cantidad de tokens, modo).

---

### H-03 — Mensajes de error internos expuestos vía REST

**Archivo:** `src/api/quiz/routes.py:42`

```python
return jsonify({"error": str(e)}), 500
```

La excepción original se devuelve al cliente HTTP. Puede contener: configuraciones, rutas de archivos, o detalles del LLM.

En Socket.IO (`socket_handler.py:54`) se usa mensaje genérico — esa es la práctica correcta.

**Impacto:** Fuga de información interna del servidor a través del endpoint REST (gateway no filtra cuerpos de respuesta).

**Mitigación:** Reemplazar con mensaje genérico + log del error real.

---

### H-04 — Llamadas HTTP al LLM sin timeout

**Archivos:** `src/services/llm/llamacpp_client.py:21-25`, `src/services/llm/external_client.py:82-86`

```python
return requests.post(
    f"{settings.LLAMACPP_URL}/completion",
    json=payload,
    stream=payload["stream"],
    # sin timeout
)
```

Si llama.cpp o el LLM externo se cuelgan, la conexión queda abierta para siempre. Con `gevent`, cada conexión colgada ocupa un worker.

**Impacto:** DoS por agotamiento de workers de gevent. Todas las conexiones ocupadas esperando un LLM que no responde.

**Mitigación:** Agregar `timeout=(5, 120)` en todas las llamadas `requests.post` al LLM.

---

## MEDIO

### M-01 — Cache RAG en memoria sin límite

**Archivo:** `src/services/rag/context_retriever.py:8`

```python
_rag_cache: dict[str, list[dict]] = {}
```

El caché crece indefinidamente con cada consulta única.

**Impacto:** DoS por memoria si se consultan temas variados. Además, datos cacheados nunca expiran: si el contenido RAG cambia, el servicio no lo refleja hasta reiniciar.

**Mitigación:** `functools.lru_cache(maxsize=500)` o agregar TTL.

---

### M-02 — `format_failed_questions` accede `correctAnswer[0]` sin validación

**Archivo:** `src/services/tutor/prompt_formatters.py:11`

```python
correct = q.get("correctAnswer")[0] or "..."
```

Si `correctAnswer` es `None`, `[]`, o no es lista, lanza `TypeError` o `IndexError`.

**Impacto:** El tutor se cae con excepción no manejada si `preguntas` tiene estructura incorrecta.

**Mitigación:**

```python
correct_list = q.get("correctAnswer", [])
if isinstance(correct_list, list) and len(correct_list) > 0:
    correct_str = correct_list[0]
else:
    correct_str = "..."
```

---

### M-03 — `.gitignore` excluye `*__init__.py`

**Archivo:** `.gitignore:6`

```
*__init__.py
```

**Impacto:** Al clonar el repo, `pip install -e .` o importaciones fallan porque los directorios no tienen `__init__.py`. El único motivo por el que funciona ahora es porque los `__pycache__` locales tienen los `.pyc`.

**Mitigación:** Cambiar a `__pycache__/` (sin asterisco):

```
__pycache__/
```

---

### M-04 — Sin validación de tipo en `preguntas`

**Archivo:** `src/api/socket_handler.py:27`

```python
preguntas = data.get("preguntas")
```

`preguntas` puede ser `None`, `string`, `dict`, etc. Se itera sobre él en `chat_orchestrator.py:23` y `prompt_formatters.py:8`.

**Impacto:** Excepción No manejada.

**Mitigación:** Validar tipo:

```python
preguntas = data.get("preguntas") or []
if not isinstance(preguntas, list):
    preguntas = []
```

---

### M-05 — Tamaño ilimitado de body en requests

**Archivo:** `src/api/quiz/routes.py:22`

```python
data = request.get_json(silent=True) or {}
```

Flask no tiene `MAX_CONTENT_LENGTH` configurado. Un atacante puede enviar payloads de varios megabytes.

**Impacto:** DoS por memoria. El gateway no necesariamente limita body size.

**Mitigación:** En `app.py` o settings:

```python
app.config["MAX_CONTENT_LENGTH"] = 1024 * 100  # 100 KB
```

---

### M-06 — `quizz-web/server.js` parsea JWT manualmente

**Archivo:** `quizz-web/server.js:9-13`

```javascript
function getJwtFromCookie(req) {
    const cookieHeader = req.headers.cookie || '';
    const match = cookieHeader.match(/(?:^|;\s*)jwtToken=([^;]*)/);
    return match ? decodeURIComponent(match[1]) : null;
}
```

Este server.js es un servidor Node.js alternativo (no el default). Toma el JWT de la cookie sin validar firma.

**Impacto:** Si alguien usa `node quizz-web/server.js` en lugar de Flask, acepta cualquier JWT.

**Mitigación:** Documentar que es solo para desarrollo, o eliminar el parseo de JWT ya que el RAG API debería recibir el token validado por el gateway.

---

## BAJO

### L-01 — Puerto expuesto en debug-info del frontend

**Archivo:** `tutor-web/index.html:278`

```html
<div class="debug-info">PROMPTING_URL: http://localhost:8085</div>
```

**Impacto:** Menor — visible solo en desarrollo.

---

### L-02 — `gevent.monkey.patch_all()` global

**Archivo:** `app.py:1-2`

```python
import gevent.monkey
gevent.monkey.patch_all()
```

**Impacto:** Puede causar bugs intermitentes con threading de otras librerías.

---

### L-03 — DEBUG activo por defecto

**Archivo:** `src/config/settings.py:13`

```python
DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"
```

**Impacto:** El debugger de Werkzeug expone un inspector interactivo. En producción, detrás del gateway esto se mitiga parcialmente.

**Mitigación:** Documentar que en producción `DEBUG=false`.

---

### L-04 — No hay Content-Security-Policy

Los frontends no envían headers de seguridad HTTP (`CSP`, `X-Frame-Options`, `HSTS`).

**Impacto:** Bajo — los frontends son mayormente texto plano sin scripts externos aparte de Socket.IO CDN.

---

## Bugs funcionales

### B-01 — Cache RAG nunca expira (data stale)

**Archivo:** `src/services/rag/context_retriever.py:40`

### B-02 — `preguntas` pasado a `format_failed_questions` puede ser falsy

**Archivo:** `src/services/tutor/prompt_formatters.py:4`

```python
def format_failed_questions(preguntas: list) -> str:
    if not preguntas:
        return "No hay errores previos."
```

Si `preguntas` es `[]` funciona. Pero si viene como `None` desde `socket_handler.py:27`, Python lo trata como falsy, entonces funciona por accidente. La anotación de tipo `list` no se enforcea en runtime.

---

## Prioridad de remediación

| # | Hallazgo | Dónde | Esfuerzo |
|---|----------|-------|----------|
| 1 | **H-01** PromptGuard + límites de entrada | `socket_handler.py`, `quiz/routes.py` + nuevo módulo | 3-4 días |
| 2 | **H-04** Timeouts en requests LLM | `llamacpp_client.py`, `external_client.py` | 30 min |
| 3 | **H-02** Truncar prompts en logs | `chat_orchestrator.py:46`, `quiz_generator.py:17` | 15 min |
| 4 | **H-03** Error genérico en REST | `quiz/routes.py:42` | 10 min |
| 5 | **M-03** Corregir `.gitignore` | `.gitignore:6` | 5 min |
| 6 | **M-01** LRU cache en RAG | `context_retriever.py:8` | 15 min |
| 7 | **M-02** Validar `correctAnswer` | `prompt_formatters.py:11` | 10 min |
| 8 | **M-04** Validar tipo de `preguntas` | `socket_handler.py:27` | 10 min |
| 9 | **M-05** `MAX_CONTENT_LENGTH` | `app.py` o `settings.py` | 5 min |
| 10 | **M-06** Documentar server.js | `docs/development.md` | 5 min |
