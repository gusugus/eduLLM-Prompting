# Seguridad

> Auditoría completa en `docs/security-audit.md` (20 hallazgos: 6 críticos, 4 altos, 6 medios, 4 bajos).

---

## Prompt injection

Ambos frontends (`tutor-web` y `quizz-web`) exponen campos de texto libre que se inyectan en el prompt del LLM.

### Quizz-web: "Observaciones para la IA"

El campo `observaciones` permite al usuario escribir texto que va al prompt del quiz.

| Riesgo | Descripción | Impacto |
|--------|-------------|---------|
| **Role override** | Intenta cambiar el rol del asistente | Media — mitigado por sistema prompt + GBNF |
| **Off-topic** | Pide contenido ajeno al tema | Baja — el LLM sigue el sistema prompt |
| **Formato inválido** | Fuerza salida distinta a JSON | Baja — la gramática GBNF bloquea cualquier desviación |

**Mitigaciones:**
1. **Gramática GBNF obligatoria** — El LLM no puede desviarse del JSON definido en `rules/quiz_generation.gbnf`.
2. **Sistema prompt fijo** — `build_quiz_prompt()` controla el prompt base. Las observaciones se agregan al final sin sobrescribir reglas.
3. **LLM local** — llama.cpp corre en infraestructura controlada. No hay APIs externas donde un injection podría escalar.
4. **Logs auditables** — Cada generación queda en log (`[QUIZ] Prompt: ...`).

### Tutor-web: campo de mensaje

El campo de texto del chat se envía vía Socket.IO como `tutor:ask` y se inyecta directamente en el prompt del LLM.

| Riesgo | Descripción | Impacto |
|--------|-------------|---------|
| **Prompt injection** | Usuario intenta cambiar el comportamiento del tutor | Media — el sistema prompt mitiga parcialmente |
| **Extracción de datos** | Intenta extraer información del modelo o del sistema | Baja — el modelo local no expone datos sensibles |
| **Inyección de instrucciones** | Intenta que el LLM ejecute acciones ajenas a la tutoría | Media — el sistema prompt define el rol de tutor |

**Mitigaciones:**
1. **Sistema prompt fijo** — El backend construye el prompt con el rol de tutor + reglas de `tutor_rules.md`.
2. **Modo tutor forzado** — El frontend (`tutor-web`) siempre envía `materia: "consulta"` en cada `tutor:ask`, lo que fuerza el modo tutor con reglas de `tutor_rules.md`.
3. **LLM local** — Sin acceso a internet ni APIs externas.
4. **Logs auditables** — Todo prompt enviado queda registrado (`[TUTOR] Prompt: ...`).

### Prompt Guard (diseño completo)

Ver `docs/prompt-guard-design.md` para el diseño del sistema de detección multicapa:

- 7 detectores (pattern multi-idioma, homoglifos, entropía, boundary breaking, idioma, estructural, repetición)
- Orquestador con interfaz abstracta
- Modos reject / sanitize / warn
- Patrones en YAML externo para editar sin tocar código

## XSS y CSRF

- **Quizz-web**: las observaciones se envían como JSON al backend, nunca se renderizan sin escapado. La respuesta del LLM se muestra en un `<pre>` (texto plano).
- **Tutor-web**: el mensaje del usuario se renderiza con `innerText` (no `innerHTML`), safe por construcción. La respuesta del LLM también usa `innerText`.

Ambos frontends usan `Content-Type: application/json` para envío de datos.

## Conexiones

### Tutor-web (Socket.IO)

El tutor-web se conecta directamente a `localhost:5000` vía Socket.IO con `cors_allowed_origins="*"`. El `clientId` viene por query param o se genera aleatoriamente. Los mensajes se emiten como eventos `tutor:ask` y se reciben vía `tutor:chunk` / `tutor:completed`.

### Quizz-web (REST + proxy)

- `GET /api/temas` → proxy en Flask (`frontend_routes.py`) o en `server.js` (puerto 3004) → RAG API (con JWT desde cookie HTTP-only)
- `POST /api/generate-quiz` → directo a `localhost:5000` (Flask con CORS habilitado)

### Autenticación JWT desde cookie

Cada request entrante lleva el JWT en la cookie HTTP-only `jwtToken`. Un `before_request` en `app.py` lo extrae y lo adjunta como `request.jwt_token`. Toda la cadena de servicios lo propaga como parámetro explícito hasta `context_retriever.py`, donde se usa como `Authorization: Bearer <token>` en las llamadas al RAG.

## Almacenamiento local (tutor-web)

El tutor-web guarda el historial de chat en `localStorage` por `clientId`. Solo persisten los últimos 10 mensajes. No se almacenan datos sensibles.

## Dependencias

| Componente | Riesgo | Mitigación |
|-----------|--------|------------|
| llama.cpp | Ejecución de modelos locales | Solo expuesto vía API local (puerto 8080), no accesible desde frontends |
| Flask + SocketIO | CORS abierto (`*`) | Solo en red interna; en producción requiere reverse proxy con restricciones |
| RAG API | Token Bearer en texto plano | Token desde cookie HTTP-only `jwtToken` (por request) o fallback a `RAG_API_TOKEN` en `.env` |
| Socket.IO (tutor-web) | Conexión directa sin autenticación | El servidor acepta cualquier origen; en producción requiere `clientId` validado |
