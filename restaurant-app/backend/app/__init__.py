import os
from flask import Flask
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()


def create_app():
    app = Flask(__name__)
    CORS(app, resources={r"/api/*": {"origins": os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")}})
    app.config["JSON_SORT_KEYS"] = False
    from .routes import api
    app.register_blueprint(api, url_prefix="/api")
    return app
