from pathlib import Path
import requests
from flask import Blueprint, request

from src.config.settings import get_settings
from src.config.logger import get_logger

logger = get_logger(__name__)

frontend_bp = Blueprint("frontend", __name__)
settings = get_settings()

PROJECT_ROOT = Path(__file__).parent.parent.parent
TUTOR_WEB = PROJECT_ROOT / "tutor-web" / "index.html"


@frontend_bp.route("/")
def index():
    return {"service": "ms-prompting", "status": "ok"}


@frontend_bp.route("/tutor")
def tutor_web():
    html = TUTOR_WEB.read_text(encoding="utf-8")
    id_partida = request.args.get("idPartidaEstudiante", type=int)
    if id_partida:
        inject = (
            f'<script>window.idPartidaEstudiante={id_partida};</script>'
        )
        html = html.replace("</head>", f"{inject}</head>")
        logger.info(f"idPartidaEstudiante={id_partida} injected into tutor page")
    return html, 200, {"Content-Type": "text/html; charset=utf-8"}


@frontend_bp.route("/api/temas")
def proxy_temas():
    headers = {}
    if request.jwt_token:
        headers["Authorization"] = f"Bearer {request.jwt_token}"
    try:
        resp = requests.get(
            f"{settings.RAG_API_URL}/api/rag/temas",
            headers=headers,
            timeout=10,
        )
        if not resp.ok:
            return {"error": "RAG API error"}, resp.status_code
        return resp.json()
    except requests.exceptions.ConnectionError:
        return {"error": "RAG API not reachable"}, 503
