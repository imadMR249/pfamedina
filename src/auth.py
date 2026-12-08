"""Gestion de l'authentification, des sessions et du contrôle d'accès (Client / Admin)."""

from __future__ import annotations

from functools import wraps
from typing import Any, Callable

from flask import g, jsonify, redirect, render_template, request, session, url_for

from config import DB_PATH
from src.db import get_connection, get_user_by_id


def load_current_user() -> dict[str, Any] | None:
    """Charge l'utilisateur connecté depuis la session Flask dans `g.user`."""
    user_id = session.get("user_id")
    if not user_id:
        g.user = None
        return None
    conn = get_connection(DB_PATH)
    try:
        user = get_user_by_id(conn, int(user_id))
    finally:
        conn.close()
    if not user:
        session.clear()
        g.user = None
        return None
    g.user = user
    return user


def login_required(view: Callable):
    """Redirige vers /connexion si aucun utilisateur n'est connecté."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not g.get("user"):
            return redirect(url_for("pages.connexion", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view: Callable):
    """Autorise uniquement le rôle 'admin' (Amine) sur les pages HTML protégées."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        user = g.get("user")
        if not user:
            return redirect(url_for("pages.connexion", next=request.path))
        if user["role"] != "admin":
            return (
                render_template(
                    "forbidden.html",
                    active_page="",
                    message="Accès réservé à l'administrateur (Amine). Les clients ne peuvent pas consulter le tableau de bord global ni les devis des autres clients.",
                ),
                403,
            )
        return view(*args, **kwargs)

    return wrapped


def api_login_required(view: Callable):
    """Retourne 401 JSON si l'appel API n'est pas authentifié."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not g.get("user"):
            return (
                jsonify(
                    {
                        "error": "Authentification requise. Veuillez vous connecter ou créer un compte client.",
                        "login_url": "/connexion",
                    }
                ),
                401,
            )
        return view(*args, **kwargs)

    return wrapped


def api_admin_required(view: Callable):
    """Retourne 401/403 JSON si l'utilisateur n'est pas administrateur."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        user = g.get("user")
        if not user:
            return jsonify({"error": "Authentification requise."}), 401
        if user["role"] != "admin":
            return (
                jsonify(
                    {
                        "error": "Accès refusé : réservé à l'administrateur (Amine)."
                    }
                ),
                403,
            )
        return view(*args, **kwargs)

    return wrapped
