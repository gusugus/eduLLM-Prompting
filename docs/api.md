# API

## REST

### `GET /health`

Health check del servicio.

**Respuesta:**
```json
{
  "status": "ok",
  "service": "prompting"
}
```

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
  "materia": "Biologia"
}
```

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
