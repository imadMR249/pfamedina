"""Point d'entrée de l'application web Flask AIRPRO MAROC."""

from __future__ import annotations

from flask import Flask, g

from config import CHARTS_DIR, DB_PATH, GENERATED_DEVIS_DIR, SECRET_KEY
from routes.api import api_bp
from routes.pages import pages_bp
from src.auth import load_current_user
from src.db import init_db
from src.ml_recommender import RecommenderService
from src.nlp_chatbot import ChatbotService


def create_app() -> Flask:
    """Construit et configure l'application Flask AIRPRO MAROC."""
    app = Flask(__name__)
    app.config["JSON_AS_ASCII"] = False
    app.config["SECRET_KEY"] = SECRET_KEY

    GENERATED_DEVIS_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    init_db(force_reseed=False, db_path=DB_PATH)

    recommender = RecommenderService()
    recommender.load()
    chatbot = ChatbotService()
    chatbot.load()

    app.config["RECOMMENDER"] = recommender
    app.config["CHATBOT"] = chatbot

    @app.before_request
    def _load_user():
        load_current_user()

    @app.context_processor
    def _inject_user():
        return {"current_user": g.get("user")}

    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp)
    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
