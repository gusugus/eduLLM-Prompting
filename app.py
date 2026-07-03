import gevent.monkey
gevent.monkey.patch_all()

from flask import Flask, request
from flask_cors import CORS
from flask_socketio import SocketIO

from src.config.settings import get_settings
from src.config.logger import setup_logger, get_logger
from src.database.connection import DatabaseConnection
from src.database.models.retroalimentacion import Base
from src.api.health_routes import health_bp
from src.api.quiz import quiz_bp
from src.api.frontend_routes import frontend_bp
from src.api.socket_handler import register_handlers
from src.services.retroalimentacion import retroalimentacion_service as retro_service

settings = get_settings()
setup_logger()
logger = get_logger(__name__)


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = settings.SECRET_KEY
    CORS(app)
    app.register_blueprint(health_bp)
    app.register_blueprint(quiz_bp, url_prefix="")
    app.register_blueprint(frontend_bp)

    if settings.DATABASE_URL:
        DatabaseConnection.initialize(settings.DATABASE_URL, schema=settings.DB_SCHEMA)
        Base.metadata.create_all(DatabaseConnection.get_engine())
        logger.info(f"Database tables created/verified (schema={settings.DB_SCHEMA})")
        retro_service.init_buffer()

    @app.before_request
    def _attach_jwt():
        request.jwt_token = request.cookies.get(settings.AUTH_COOKIE_NAME)

    sio = SocketIO(app, cors_allowed_origins="*")
    register_handlers(sio)
    return app, sio


app, sio = create_app()

if __name__ == "__main__":
    sio.run(app, host=settings.HOST, port=settings.PORT, debug=settings.DEBUG)
