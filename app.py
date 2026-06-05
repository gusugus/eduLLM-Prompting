import eventlet
eventlet.monkey_patch()

from flask import Flask
from flask_cors import CORS
from flask_socketio import SocketIO

from src.config.settings import get_settings
from src.config.logger import setup_logger
from src.api.health_routes import health_bp
from src.api.socket_handler import register_handlers

settings = get_settings()
setup_logger()


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = settings.SECRET_KEY
    CORS(app)
    app.register_blueprint(health_bp)

    sio = SocketIO(app, cors_allowed_origins="*")
    register_handlers(sio)
    return app, sio


app, sio = create_app()

if __name__ == "__main__":
    sio.run(app, host=settings.HOST, port=settings.PORT, debug=settings.DEBUG)
