"""Routes des pages HTML (Jinja2) de la plateforme AIRPRO MAROC."""

from __future__ import annotations

from flask import Blueprint, current_app, g, redirect, render_template, request, session, url_for

from src.auth import admin_required, login_required

pages_bp = Blueprint("pages", __name__)


@pages_bp.route("/")
def index():
    recommender = current_app.config["RECOMMENDER"]
    chatbot = current_app.config["CHATBOT"]
    rec_metrics = recommender.get_metrics()
    chat_metrics = chatbot.get_metrics()
    return render_template(
        "index.html",
        active_page="accueil",
        rec_metrics=rec_metrics,
        chat_metrics=chat_metrics,
    )


@pages_bp.route("/catalogue")
def catalogue():
    return render_template("catalogue.html", active_page="catalogue")


@pages_bp.route("/recommandation")
def recommandation():
    recommender = current_app.config["RECOMMENDER"]
    options = recommender.get_options()
    metrics = recommender.get_metrics()
    return render_template(
        "recommandation.html",
        active_page="recommandation",
        options=options,
        metrics=metrics,
    )


@pages_bp.route("/assistant")
def assistant():
    chatbot = current_app.config["CHATBOT"]
    metrics = chatbot.get_metrics()
    return render_template(
        "assistant.html",
        active_page="assistant",
        chat_metrics=metrics,
    )


@pages_bp.route("/devis")
@login_required
def devis():
    compresseur_id = request.args.get("compresseur", "CMP010")
    return render_template(
        "devis.html",
        active_page="devis",
        selected_compresseur=compresseur_id,
    )


@pages_bp.route("/dashboard")
@admin_required
def dashboard():
    return render_template("dashboard.html", active_page="dashboard")


@pages_bp.route("/connexion")
def connexion():
    if g.get("user"):
        target = "pages.dashboard" if g.user["role"] == "admin" else "pages.devis"
        return redirect(url_for(target))
    next_url = request.args.get("next", "")
    return render_template("connexion.html", active_page="connexion", next_url=next_url)


@pages_bp.route("/inscription")
def inscription():
    if g.get("user"):
        return redirect(url_for("pages.index"))
    return render_template("inscription.html", active_page="inscription")


@pages_bp.route("/deconnexion")
def deconnexion():
    session.clear()
    return redirect(url_for("pages.index"))
