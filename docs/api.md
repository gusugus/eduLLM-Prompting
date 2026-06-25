# API

## REST

### `GET /`

Estado del servicio.

**Respuesta:**
```json
{
  "service": "ms-prompting",
  "status": "ok"
}
```

### `GET /health`

Health check.

**Respuesta:**
```json
{
  "status": "ok",
  "service": "prompting"
}
```

### `GET /tutor`

Sirve el frontend del tutor (chat interactivo vía Socket.IO).

**Query params:**
| Parámetro | Tipo | Descripción |
|-----------|------|-------------|
| `idPartidaEstudiante` | `int` | (opcional) ID de la partida del estudiante, se inyecta en el frontend para que el backend guarde la retroalimentación al completar la respuesta

### `GET /quiz` y `GET /api/quiz`

Sirve el frontend de generación de quizzes.

### `GET /api/temas`

Proxy al RAG API. Obtiene la lista de temas curriculares con sus subtemas.

**Respuesta:**
```json
[
  {
    "tema": "Tema 1: La Complejidad de la Vida...",
    "subtemas": ["Aportes de Carlos Linneo", "..."]
  }
]
```

### `POST /api/generate-quiz` y `POST /api/quiz/generate`

Genera un cuestionario usando el LLM con contexto RAG. También accesible desde `POST /api/profesor/cuestionarios`.

**Payload:**
```json
{
  "cantidad": 5,
  "nombre": "Tema 1: La Complejidad de la Vida...",
  "temas": ["Aportes de Carlos Linneo", "Sistema de clasificación taxonómica"],
  "observaciones": "Nivel secundario"
}
```

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `cantidad` | `int` | Número de preguntas (default: 5) |
| `nombre` | `string` | Tema curricular (se envía al RAG) |
| `temas` | `string[]` | Subtemas (se envía al RAG) |
| `observaciones` | `string` | Instrucciones adicionales para el prompt |
| `profesor_id` | `int` | (opcional) ID del profesor para guardar en Profesor-Back |
| `materia_id` | `int` | (opcional) ID de la materia para guardar en Profesor-Back |

**Flujo:**
1. Servidor consulta `POST /api/rag/query-by-subtema` con `temas` (subtemas) para obtener contexto RAG
2. Documentos RAG se inyectan en el prompt junto con `nombre`, `cantidad`, `observaciones`
3. Se aplica gramática GBNF y se envía al LLM (llama.cpp o external)

**Flujo adicional (si se proveen `profesor_id` y `materia_id`):**
4. Se transforman las preguntas al formato de Profesor-Back y se envían a `POST /api/profesor/cuestionarios`
5. Si el guardado falla, se retorna el quiz igualmente con un mensaje informativo

**Respuesta exitosa (sin profesor_id/materia_id):**
```json
{
  "success": true,
  "msg": "Cuestionario generado",
  "quiz": {
    "subject": "Biología Celular",
    "questions": [...]
  }
}
```

**Respuesta exitosa (con profesor_id/materia_id, guardado ok):**
```json
{
  "success": true,
  "msg": "Cuestionario creado y guardado",
  "quiz": { ... }
}
```

**Respuesta exitosa (con profesor_id/materia_id, guardado falló):**
```json
{
  "success": true,
  "msg": "Cuestionario generado pero no se pudo guardar",
  "quiz": { ... }
}
```

**Error:**
```json
{
  "success": false,
  "msg": "Error al generar las preguntas"
}
```

## Persistencia (PostgreSQL)

### `tbl_t_retroalimentacion_llm`

Cuando el frontend envía `idPartidaEstudiante` en el evento `tutor:ask`, al completar la respuesta del LLM se persiste automáticamente:

| Columna | Descripción |
|---------|-------------|
| `id_retroalimentacion` | PK, autoincremental |
| `partida_estudiante_id` | ID de la partida del estudiante |
| `preguntas_falladas` | JSON del array de preguntas falladas |
| `prompt_enviado` | Prompt completo enviado al LLM |
| `respuesta_llm` | Respuesta completa generada |
| `modelo_usado` | Nombre del modelo (ej: `llama.cpp` o `gpt-4`) |
| `fecha_creacion` | Timestamp UTC de creación |
| `usuario_creacion` | `"system"` |
| `fecha_modificacion` | Timestamp UTC de modificación |
| `usuario_modificacion` | `"system"` |
| `estado` | `1` (activo) |

La tabla se crea automáticamente al iniciar la aplicación si `DATABASE_URL` está configurada.

## WebSocket (Socket.IO)

### Conexión

```js
const socket = io("http://localhost:5000", {
  transports: ["websocket"],
});
```

### Eventos Cliente → Servidor

#### `tutor:ask`

Envía un mensaje al tutor LLM.

**Payload:**
```json
{
  "sessionId": "uuid-de-sesion",
  "message": "Explicame la fotosintesis",
  "history": [
    { "role": "user", "content": "..." },
    { "role": "assistant", "content": "..." }
  ],
  "preguntas": [
    {
      "question": "¿Qué es X?",
      "answers": ["a", "b", "c", "d"],
      "correctAnswer": ["a"],
      "playerAnswer": "b",
      "studentAnswer": "b"
    }
  ],
  "materia": "Biologia",
  "idPartidaEstudiante": 17
}
```

**Nuevo campo `idPartidaEstudiante`:** Si se provee, al completar la respuesta del LLM se guarda automáticamente un registro en `tbl_t_retroalimentacion_llm` con las preguntas falladas, el prompt enviado, la respuesta generada y el modelo usado.

#### `tutor:getFailedQuestions`

Solicita las preguntas fallidas del estudiante.

**Payload:**
```json
{
  "sessionId": "uuid-de-sesion"
}
```

#### `professor:generateQuiz`

Solicita la generación de un cuestionario.

**Payload:**
```json
{
  "cantidad": 5,
  "nombre": "Biología Celular",
  "temas": ["célula eucariota", "mitosis"],
  "observaciones": "Nivel secundario, preguntas conceptuales"
}
```

### Eventos Servidor → Cliente

#### `tutor:chunk`

Fragmento de la respuesta del LLM.

```json
{
  "content": "La fotosintesis es...",
  "thought": "(el razonamiento interno del modelo)"
}
```

#### `tutor:completed`

Indica que la respuesta ha terminado.

```json
{}
```

#### `tutor:error`

Error durante la generación.

```json
{
  "message": "El servidor LLM no está respondiendo."
}
```

#### `tutor:failedQuestions`

Respuesta a `tutor:getFailedQuestions`.

```json
{
  "questions": []
}
```

#### `professor:quizGenerated`

Respuesta exitosa a `professor:generateQuiz`.

```json
{
  "quiz": {
    "subject": "Biología Celular",
    "questions": [...]
  }
}
```

#### `professor:error`

Error durante la generación del quiz.

```json
{
  "message": "El servidor LLM no está respondiendo."
}
```
