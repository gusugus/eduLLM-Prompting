import requests
from src.config.settings import get_settings
from src.config.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()


def _parse_option(option_text: str) -> tuple[str, str]:
    parts = option_text.split("||||", 1)
    texto = parts[0].strip()
    retro = parts[1].strip() if len(parts) > 1 else ""
    return texto, retro


def transform_quiz_to_profesor_format(quiz: dict, profesor_id: int, materia_id: int, titulo: str) -> dict:
    questions = quiz.get("questions", [])
    preguntas = []
    for q in questions:
        opciones = []
        options = q.get("options", [])
        solutions = q.get("solutions", [])
        for idx, raw in enumerate(options):
            texto, retro = _parse_option(raw)
            opciones.append({
                "texto": texto,
                "retroalimentacion": retro,
                "orden": idx + 1,
                "es_correcta": idx in solutions,
            })
        preguntas.append({
            "texto": q.get("question", ""),
            "tipo": "single_choice",
            "tiempo_limite": q.get("time", 20),
            "cooldown": q.get("cooldown", 10),
            "opciones": opciones,
        })
    return {
        "profesor_id": profesor_id,
        "materia_id": materia_id,
        "titulo": titulo,
        "esIA": True,
        "preguntas": preguntas,
    }


def save_quiz(quiz: dict, token: str | None = None) -> dict:
    url = f"{settings.PROFESOR_API_URL}/api/profesor/cuestionarios"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    try:
        resp = requests.post(url, json=quiz, headers=headers, timeout=10)
        if resp.ok:
            result = resp.json()
            logger.info(f"[PROFESOR] Quiz saved successful")
            return result
        else:
            logger.error(f"[PROFESOR] Error saving quiz: {resp.status_code} {resp.text}")
            return {"success": False, "msg": "Error al guardar el cuestionario en el servidor profesor"}
    except requests.exceptions.ConnectionError as ex:
        logger.error(f"[PROFESOR] Profesor API not reachable at {url}. Error: {ex}")
        return {"success": False, "msg": "El API para crear preguntas no está disponible"}
    except Exception as e:
        logger.error(f"[PROFESOR] Unexpected error: {e}")
        return {"success": False, "msg": "Error interno al guardar el cuestionario"}