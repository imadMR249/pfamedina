"""Routes API REST JSON, Authentification & PDF pour AIRPRO MAROC."""

from __future__ import annotations

from flask import Blueprint, current_app, g, jsonify, request, send_file, session

from config import CHARTS_DIR, DB_PATH, GENERATED_DEVIS_DIR
from src.analytics import compute_dashboard_analytics, generate_matplotlib_overview
from src.auth import api_admin_required, api_login_required
from src.db import (
    authenticate_user,
    create_client_and_devis,
    get_connection,
    next_sequential_id,
    register_client_user,
)
from src.pdf_generator import generate_devis_pdf

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "AIRPRO MAROC"})


@api_bp.route("/auth/me", methods=["GET"])
def auth_me():
    user = g.get("user")
    return jsonify({"authenticated": bool(user), "user": user})


@api_bp.route("/auth/register", methods=["POST"])
def auth_register():
    payload = request.get_json(silent=True) or {}
    nom = (payload.get("nom_complet") or "").strip()
    email = (payload.get("email") or "").strip()
    password = payload.get("password") or ""
    if not nom or not email or len(password) < 6:
        return (
            jsonify(
                {
                    "error": "Nom complet, email valide et mot de passe (6 caractères minimum) requis."
                }
            ),
            400,
        )

    conn = get_connection(DB_PATH)
    try:
        user = register_client_user(
            conn,
            nom_complet=nom,
            email=email,
            password=password,
            ville=payload.get("ville") or "Casablanca",
            secteur_activite=payload.get("secteur_activite") or "Atelier mécanique",
            type_client=payload.get("type_client") or "Entreprise",
            ice=payload.get("ice") or "",
            telephone=payload.get("telephone") or "",
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 409
    finally:
        conn.close()

    session["user_id"] = user["id_user"]
    session["role"] = user["role"]
    return jsonify({"user": user, "redirect": "/devis"}), 201


@api_bp.route("/auth/login", methods=["POST"])
def auth_login():
    payload = request.get_json(silent=True) or {}
    identifier = (payload.get("email") or payload.get("identifier") or "").strip()
    password = payload.get("password") or ""
    if not identifier or not password:
        return jsonify({"error": "Identifiant et mot de passe requis."}), 400

    conn = get_connection(DB_PATH)
    try:
        user = authenticate_user(conn, identifier, password)
    finally:
        conn.close()

    if not user:
        return jsonify({"error": "Identifiants invalides."}), 401

    session["user_id"] = user["id_user"]
    session["role"] = user["role"]
    default_redirect = "/dashboard" if user["role"] == "admin" else "/devis"
    return jsonify({"user": user, "redirect": payload.get("next") or default_redirect})


@api_bp.route("/auth/logout", methods=["POST"])
def auth_logout():
    session.clear()
    return jsonify({"ok": True})


@api_bp.route("/compresseurs", methods=["GET"])
def list_compresseurs():
    q = (request.args.get("q") or "").strip().lower()
    types = request.args.getlist("type")
    budget_max = request.args.get("budget_max", type=float)
    power_bins = request.args.getlist("power")
    include_pieces = request.args.get("include_pieces", "1") == "1"

    conn = get_connection(DB_PATH)
    try:
        rows = conn.execute("SELECT * FROM compresseurs ORDER BY prix_vente_mad ASC").fetchall()
        pieces_rows = conn.execute("SELECT * FROM pieces_detachees ORDER BY prix_vente_mad ASC").fetchall()
    finally:
        conn.close()

    items = []
    for r in rows:
        item = dict(r)
        item["kind"] = "compresseur"
        if types and item["type_compresseur"] not in types and "Pièces détachées" not in types:
            continue
        if types and "Pièces détachées" in types and item["type_compresseur"] not in types:
            continue
        if budget_max is not None and item["prix_vente_mad"] > budget_max:
            continue
        if power_bins:
            kw = item["puissance_kw"]
            matched_bin = (
                ("lt5" in power_bins and kw < 5)
                or ("5_15" in power_bins and 5 <= kw <= 15)
                or ("gt15" in power_bins and kw > 15)
            )
            if not matched_bin:
                continue
        if q:
            haystack = f"{item['marque']} {item['modele']} {item['type_compresseur']} {item['utilisation_principale']} {item['description']}".lower()
            if q not in haystack:
                continue
        items.append(item)

    pieces = []
    if include_pieces and (not types or "Pièces détachées" in types):
        for p in pieces_rows:
            pitem = dict(p)
            pitem["kind"] = "piece"
            pitem["type_compresseur"] = "Pièce détachée"
            if budget_max is not None and pitem["prix_vente_mad"] > budget_max:
                continue
            if q:
                hay = f"{pitem['nom']} {pitem['categorie']} {pitem['compatibilite']} {pitem['description']}".lower()
                if q not in hay:
                    continue
            pieces.append(pitem)

    return jsonify({"compresseurs": items, "pieces": pieces, "total": len(items) + len(pieces)})


@api_bp.route("/compresseurs/<comp_id>", methods=["GET"])
def get_compresseur(comp_id: str):
    conn = get_connection(DB_PATH)
    try:
        row = conn.execute(
            "SELECT * FROM compresseurs WHERE id_compresseur = ?", (comp_id,)
        ).fetchone()
    finally:
        conn.close()
    if not row:
        return jsonify({"error": "Compresseur introuvable"}), 404
    return jsonify(dict(row))


@api_bp.route("/recommander", methods=["POST"])
def recommander():
    payload = request.get_json(silent=True) or {}
    recommender = current_app.config["RECOMMENDER"]
    result = recommender.recommend(payload, top_k=3)
    user = g.get("user")

    if payload.get("save_profile", True):
        conn = get_connection(DB_PATH)
        try:
            new_id = next_sequential_id(conn, "profils_recommandation", "id_profil", "PROF", 4)
            best = result["best"]
            conn.execute(
                """
                INSERT INTO profils_recommandation (
                    id_profil, secteur_activite, utilisation_souhaitee, environnement_utilisation,
                    heures_utilisation_par_jour, type_prefere, puissance_min_souhaitee_kw,
                    pression_souhaitee_bar, debit_min_souhaite_m3_min, budget_max_mad,
                    id_compresseur_recommande, prix_compresseur_recommande_mad, score_confiance, source, id_user
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'web', ?)
                """,
                (
                    new_id,
                    payload.get("secteur_activite", "Atelier mécanique"),
                    payload.get("utilisation_souhaitee", "Outils pneumatiques"),
                    payload.get("environnement_utilisation", "Intérieur"),
                    int(payload.get("heures_utilisation_par_jour", 6)),
                    payload.get("type_prefere", "À piston"),
                    float(payload.get("puissance_min_souhaitee_kw", 3.0)),
                    float(payload.get("pression_souhaitee_bar", 8.0)),
                    float(payload.get("debit_min_souhaite_m3_min", 0.6)),
                    float(payload.get("budget_max_mad", 20000.0)),
                    best["id_compresseur"],
                    best["prix_vente_mad"],
                    best["confidence_pct"],
                    user["id_user"] if user else None,
                ),
            )
            conn.commit()
            result["id_profil"] = new_id
        finally:
            conn.close()

    return jsonify(result)


@api_bp.route("/chat", methods=["POST"])
def chat():
    payload = request.get_json(silent=True) or {}
    message = (payload.get("message") or "").strip()
    lang = payload.get("lang", "fr")
    if not message:
        return jsonify({"error": "Message vide"}), 400

    chatbot = current_app.config["CHATBOT"]
    result = chatbot.predict(message, lang=lang, log_interaction=True)

    # Si l'utilisateur demande un devis via le chatbot : uniquement s'il est connecté
    if result.get("action") == "generate_devis":
        user = g.get("user")
        if not user:
            result["auth_required"] = True
            result["response"] = (
                "Pour générer et télécharger votre devis PDF personnalisé, veuillez vous connecter ou créer un compte client."
                if lang != "ar"
                else "لإنشاء وتحميل عرض السعر PDF الخاص بكم، يرجى تسجيل الدخول أو إنشاء حساب عميل."
            )
            return jsonify(result)

        comp_id = payload.get("compresseur_id") or "CMP010"
        conn = get_connection(DB_PATH)
        try:
            comp = conn.execute(
                "SELECT * FROM compresseurs WHERE id_compresseur = ?", (comp_id,)
            ).fetchone()
            lignes = [
                {
                    "designation": f"{comp['marque']} {comp['modele']} ({comp['type_compresseur']})",
                    "quantite": 1,
                    "prix_unitaire_mad": comp["prix_vente_mad"],
                },
                {
                    "designation": "Kit filtre + huile",
                    "quantite": 1,
                    "prix_unitaire_mad": 390.0,
                },
            ]
            created = create_client_and_devis(
                conn,
                client_payload={
                    "id_client": user.get("id_client"),
                    "nom_entreprise": user.get("nom_entreprise") or user["nom_complet"],
                    "ville": user.get("ville") or "Casablanca",
                    "secteur_activite": user.get("secteur_activite") or "Atelier mécanique",
                    "type_client": user.get("type_client") or "Entreprise",
                    "ice": user.get("ice") or "",
                    "telephone": user.get("telephone") or "",
                    "email": user["email"],
                },
                compresseur_id=comp_id,
                lignes=lignes,
                utilisation="Demande via Assistant AirPro NLP",
                budget=comp["prix_vente_mad"],
                commentaire="Devis généré automatiquement depuis Assistant AirPro.",
                id_user=user["id_user"],
            )
        finally:
            conn.close()
        generate_devis_pdf(created["id_devis"], DB_PATH, GENERATED_DEVIS_DIR)
        result["devis"] = created
        result["pdf_url"] = f"/api/devis/{created['id_devis']}/pdf"

    return jsonify(result)


@api_bp.route("/devis", methods=["GET"])
@api_login_required
def list_devis():
    user = g.user
    limit = request.args.get("limit", 15, type=int)
    conn = get_connection(DB_PATH)
    try:
        if user["role"] == "admin":
            rows = conn.execute(
                """
                SELECT d.id_devis, d.numero_devis, d.date_demande, d.utilisation_souhaitee,
                       d.total_ht_mad, d.tva_mad, d.total_ttc_mad, d.statut_devis,
                       d.id_compresseur_propose, d.id_user, c.nom_entreprise, c.ville,
                       c.type_client, c.ice, comp.marque, comp.modele
                FROM devis d
                JOIN clients c ON d.id_client = c.id_client
                JOIN compresseurs comp ON d.id_compresseur_propose = comp.id_compresseur
                ORDER BY d.created_at DESC, d.id_devis DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        else:
            # Un client ne voit uniquement que SES propres devis
            rows = conn.execute(
                """
                SELECT d.id_devis, d.numero_devis, d.date_demande, d.utilisation_souhaitee,
                       d.total_ht_mad, d.tva_mad, d.total_ttc_mad, d.statut_devis,
                       d.id_compresseur_propose, d.id_user, c.nom_entreprise, c.ville,
                       c.type_client, c.ice, comp.marque, comp.modele
                FROM devis d
                JOIN clients c ON d.id_client = c.id_client
                JOIN compresseurs comp ON d.id_compresseur_propose = comp.id_compresseur
                WHERE d.id_user = ?
                ORDER BY d.created_at DESC, d.id_devis DESC
                LIMIT ?
                """,
                (user["id_user"], limit),
            ).fetchall()
    finally:
        conn.close()
    return jsonify({"devis": [dict(r) for r in rows], "scope": "all" if user["role"] == "admin" else "mine"})


@api_bp.route("/devis", methods=["POST"])
@api_login_required
def create_devis():
    user = g.user
    payload = request.get_json(silent=True) or {}
    comp_id = payload.get("id_compresseur")
    if not comp_id:
        return jsonify({"error": "id_compresseur requis"}), 400

    conn = get_connection(DB_PATH)
    try:
        comp = conn.execute(
            "SELECT * FROM compresseurs WHERE id_compresseur = ?", (comp_id,)
        ).fetchone()
        if not comp:
            return jsonify({"error": "Compresseur introuvable"}), 404

        qty = max(1, int(payload.get("quantite", 1)))
        lignes = [
            {
                "designation": f"{comp['marque']} {comp['modele']} ({comp['type_compresseur']})",
                "quantite": qty,
                "prix_unitaire_mad": comp["prix_vente_mad"],
            }
        ]
        for opt in payload.get("options", []):
            lignes.append(
                {
                    "designation": opt["designation"],
                    "quantite": max(1, int(opt.get("quantite", 1))),
                    "prix_unitaire_mad": float(opt["prix_unitaire_mad"]),
                }
            )

        use_existing_client = user["role"] == "client" and user.get("id_client")
        client_payload = {
            "id_client": user["id_client"] if use_existing_client else None,
            "nom_entreprise": payload.get("nom_entreprise") or user.get("nom_entreprise") or user["nom_complet"],
            "ville": payload.get("ville") or user.get("ville") or "Casablanca",
            "secteur_activite": payload.get("secteur_activite") or user.get("secteur_activite") or "Atelier mécanique",
            "type_client": payload.get("type_client") or user.get("type_client") or "Entreprise",
            "ice": payload.get("ice") or user.get("ice") or "",
            "telephone": payload.get("telephone") or user.get("telephone") or "",
            "email": user["email"],
        }

        created = create_client_and_devis(
            conn,
            client_payload=client_payload,
            compresseur_id=comp_id,
            lignes=lignes,
            utilisation=payload.get("utilisation_souhaitee") or comp["utilisation_principale"],
            budget=float(payload.get("budget_client_mad") or comp["prix_vente_mad"]),
            id_profil=payload.get("id_profil"),
            commentaire=payload.get("commentaire_client") or "",
            id_user=user["id_user"],
        )
    finally:
        conn.close()

    generate_devis_pdf(created["id_devis"], DB_PATH, GENERATED_DEVIS_DIR)
    created["pdf_url"] = f"/api/devis/{created['id_devis']}/pdf"
    return jsonify(created), 201


@api_bp.route("/devis/<devis_id>/pdf", methods=["GET"])
@api_login_required
def download_devis_pdf(devis_id: str):
    user = g.user
    conn = get_connection(DB_PATH)
    try:
        row = conn.execute(
            "SELECT id_devis, id_user FROM devis WHERE id_devis = ? OR numero_devis = ?",
            (devis_id, devis_id),
        ).fetchone()
    finally:
        conn.close()

    if not row:
        return jsonify({"error": "Devis introuvable"}), 404

    # Seul l'admin (Amine) ou le propriétaire du devis peut télécharger ce PDF
    if user["role"] != "admin" and row["id_user"] != user["id_user"]:
        return (
            jsonify(
                {
                    "error": "Accès refusé : vous ne pouvez télécharger que vos propres devis."
                }
            ),
            403,
        )

    pdf_path = generate_devis_pdf(row["id_devis"], DB_PATH, GENERATED_DEVIS_DIR)
    return send_file(
        str(pdf_path),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=pdf_path.name,
    )


@api_bp.route("/dashboard", methods=["GET"])
@api_admin_required
def dashboard_data():
    recommender = current_app.config["RECOMMENDER"]
    chatbot = current_app.config["CHATBOT"]
    analytics = compute_dashboard_analytics(
        DB_PATH,
        recommender_metrics=recommender.get_metrics(),
        chatbot_metrics=chatbot.get_metrics(),
    )
    conn = get_connection(DB_PATH)
    try:
        users_rows = conn.execute(
            """
            SELECT u.id_user, u.nom_complet, u.email, u.role, u.created_at,
                   c.ville, c.type_client, c.ice,
                   (SELECT COUNT(*) FROM devis d WHERE d.id_user = u.id_user) AS nb_devis
            FROM utilisateurs u
            LEFT JOIN clients c ON u.id_client = c.id_client
            ORDER BY u.role ASC, u.id_user DESC
            """
        ).fetchall()
        analytics["utilisateurs"] = [dict(r) for r in users_rows]
    finally:
        conn.close()
    return jsonify(analytics)


@api_bp.route("/charts/overview.png", methods=["GET"])
@api_admin_required
def dashboard_chart_png():
    recommender = current_app.config["RECOMMENDER"]
    chatbot = current_app.config["CHATBOT"]
    analytics = compute_dashboard_analytics(
        DB_PATH,
        recommender_metrics=recommender.get_metrics(),
        chatbot_metrics=chatbot.get_metrics(),
    )
    chart_path = generate_matplotlib_overview(analytics, CHARTS_DIR / "dashboard_matplotlib.png")
    return send_file(str(chart_path), mimetype="image/png")
