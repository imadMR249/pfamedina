"""Gestion de la base de données SQLite (7 tables) et peuplement depuis le dataset Excel."""

from __future__ import annotations

import sqlite3
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Any

from werkzeug.security import check_password_hash, generate_password_hash

from config import DATA_DIR, DB_PATH, EXCEL_DATASET_PATH

SPREADSHEET_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}

DEFAULT_PIECES_DETACHEES = [
    {
        "id_piece": "PCE001",
        "nom": "Kit filtre + huile",
        "categorie": "Pièce détachée",
        "compatibilite": "Compresseurs à piston et à vis (tous modèles)",
        "description": "Kit complet d'entretien comprenant filtre à air, filtre à huile et bidon d'huile synthétique haute performance 5L.",
        "prix_vente_mad": 390.0,
        "stock": 45,
    },
    {
        "id_piece": "PCE002",
        "nom": "Séparateur air/huile haute efficacité",
        "categorie": "Pièce détachée",
        "compatibilite": "Compresseurs à vis fixe (5.5 à 55 kW)",
        "description": "Cartouche séparatrice air/huile réduisant la teneur résiduelle en huile à moins de 3 ppm.",
        "prix_vente_mad": 1250.0,
        "stock": 18,
    },
    {
        "id_piece": "PCE003",
        "nom": "Filtre d'aspiration renforcé",
        "categorie": "Pièce détachée",
        "compatibilite": "Compresseurs BTP et environnements poussiéreux",
        "description": "Élément filtrant renforcé conçu pour retenir les poussières fines sur chantiers, menuiseries et carrosseries.",
        "prix_vente_mad": 280.0,
        "stock": 60,
    },
    {
        "id_piece": "PCE004",
        "nom": "Sécheur d'air frigorifique 1.5 m³/min",
        "categorie": "Accessoire",
        "compatibilite": "Réseaux d'air comprimé industriels et cabines peinture",
        "description": "Élimine l'humidité et la condensation dans le réseau d'air comprimé pour protéger vos outils et finitions.",
        "prix_vente_mad": 6800.0,
        "stock": 8,
    },
    {
        "id_piece": "PCE005",
        "nom": "Installation et mise en service",
        "categorie": "Service",
        "compatibilite": "Sur site partout au Maroc",
        "description": "Raccordement électrique/pneumatique, tests de pression, réglages de sécurité et formation opérateur.",
        "prix_vente_mad": 900.0,
        "stock": 999,
    },
]


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Retourne une connexion SQLite avec row_factory et clés étrangères activées."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_schema(conn: sqlite3.Connection) -> None:
    """Crée les 7 tables relationnelles de la plateforme AIRPRO MAROC."""
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS compresseurs (
            id_compresseur TEXT PRIMARY KEY,
            marque TEXT NOT NULL,
            modele TEXT NOT NULL,
            type_compresseur TEXT NOT NULL,
            puissance_kw REAL NOT NULL,
            pression_max_bar REAL NOT NULL,
            debit_m3_min REAL NOT NULL,
            capacite_reservoir_l INTEGER NOT NULL DEFAULT 0,
            description TEXT NOT NULL,
            utilisation_principale TEXT NOT NULL,
            prix_vente_mad REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS pieces_detachees (
            id_piece TEXT PRIMARY KEY,
            nom TEXT NOT NULL,
            categorie TEXT NOT NULL,
            compatibilite TEXT NOT NULL,
            description TEXT NOT NULL,
            prix_vente_mad REAL NOT NULL,
            stock INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS clients (
            id_client TEXT PRIMARY KEY,
            nom_entreprise TEXT NOT NULL,
            ville TEXT NOT NULL,
            secteur_activite TEXT NOT NULL,
            type_client TEXT NOT NULL,
            ice TEXT DEFAULT '',
            telephone TEXT DEFAULT '',
            email TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS utilisateurs (
            id_user INTEGER PRIMARY KEY AUTOINCREMENT,
            nom_complet TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'client' CHECK (role IN ('client', 'admin')),
            id_client TEXT DEFAULT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (id_client) REFERENCES clients(id_client)
        );

        CREATE TABLE IF NOT EXISTS profils_recommandation (
            id_profil TEXT PRIMARY KEY,
            secteur_activite TEXT NOT NULL,
            utilisation_souhaitee TEXT NOT NULL,
            environnement_utilisation TEXT NOT NULL,
            heures_utilisation_par_jour INTEGER NOT NULL,
            type_prefere TEXT NOT NULL,
            puissance_min_souhaitee_kw REAL NOT NULL,
            pression_souhaitee_bar REAL NOT NULL,
            debit_min_souhaite_m3_min REAL NOT NULL,
            budget_max_mad REAL NOT NULL,
            id_compresseur_recommande TEXT NOT NULL,
            prix_compresseur_recommande_mad REAL NOT NULL,
            score_confiance REAL DEFAULT NULL,
            source TEXT NOT NULL DEFAULT 'dataset',
            id_user INTEGER DEFAULT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (id_compresseur_recommande) REFERENCES compresseurs(id_compresseur)
        );

        CREATE TABLE IF NOT EXISTS devis (
            id_devis TEXT PRIMARY KEY,
            numero_devis TEXT UNIQUE NOT NULL,
            date_demande TEXT NOT NULL,
            id_client TEXT NOT NULL,
            id_profil TEXT DEFAULT NULL,
            id_user INTEGER DEFAULT NULL,
            utilisation_souhaitee TEXT NOT NULL,
            budget_client_mad REAL NOT NULL DEFAULT 0,
            id_compresseur_propose TEXT NOT NULL,
            description_compresseur_proposee TEXT NOT NULL,
            prix_propose_mad REAL NOT NULL,
            total_ht_mad REAL NOT NULL,
            tva_mad REAL NOT NULL,
            total_ttc_mad REAL NOT NULL,
            statut_devis TEXT NOT NULL DEFAULT 'En attente',
            commentaire_client TEXT DEFAULT '',
            pdf_filename TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (id_client) REFERENCES clients(id_client),
            FOREIGN KEY (id_profil) REFERENCES profils_recommandation(id_profil),
            FOREIGN KEY (id_compresseur_propose) REFERENCES compresseurs(id_compresseur)
        );

        CREATE TABLE IF NOT EXISTS lignes_devis (
            id_ligne INTEGER PRIMARY KEY AUTOINCREMENT,
            id_devis TEXT NOT NULL,
            designation TEXT NOT NULL,
            quantite INTEGER NOT NULL DEFAULT 1,
            prix_unitaire_mad REAL NOT NULL,
            total_ligne_mad REAL NOT NULL,
            FOREIGN KEY (id_devis) REFERENCES devis(id_devis) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS interactions_chatbot (
            id_interaction INTEGER PRIMARY KEY AUTOINCREMENT,
            message_utilisateur TEXT NOT NULL,
            message_normalise TEXT NOT NULL,
            intention_detectee TEXT NOT NULL,
            confiance REAL NOT NULL,
            est_repli INTEGER NOT NULL DEFAULT 0,
            reponse_bot TEXT NOT NULL,
            langue TEXT NOT NULL DEFAULT 'fr',
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE INDEX IF NOT EXISTS idx_profils_comp ON profils_recommandation(id_compresseur_recommande);
        CREATE INDEX IF NOT EXISTS idx_devis_date ON devis(date_demande);
        CREATE INDEX IF NOT EXISTS idx_devis_statut ON devis(statut_devis);
        CREATE INDEX IF NOT EXISTS idx_lignes_devis ON lignes_devis(id_devis);
        """
    )

    # Migration douce pour les bases déjà existantes
    for table_name in ("devis", "profils_recommandation"):
        cols = [r[1] for r in conn.execute(f"PRAGMA table_info({table_name})").fetchall()]
        if "id_user" not in cols:
            conn.execute(f"ALTER TABLE {table_name} ADD COLUMN id_user INTEGER DEFAULT NULL;")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_devis_user ON devis(id_user);")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON utilisateurs(email);")


def _read_xlsx_sheet(zf: zipfile.ZipFile, entry_name: str) -> list[list[str]]:
    """Lit une feuille XLSX (inlineStr / numeric) sans dépendance externe."""
    root = ET.fromstring(zf.read(entry_name))
    rows: list[list[str]] = []
    for row in root.findall(".//m:sheetData/m:row", SPREADSHEET_NS):
        values: list[str] = []
        for cell in row.findall("m:c", SPREADSHEET_NS):
            is_node = cell.find("m:is/m:t", SPREADSHEET_NS)
            v_node = cell.find("m:v", SPREADSHEET_NS)
            if is_node is not None and is_node.text is not None:
                values.append(is_node.text)
            elif v_node is not None and v_node.text is not None:
                values.append(v_node.text)
            else:
                values.append("")
        rows.append(values)
    return rows


def init_db(force_reseed: bool = False, db_path: Path = DB_PATH) -> dict[str, int]:
    """Initialise la base SQLite et la peuple à partir du fichier Excel du projet."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = get_connection(db_path)
    try:
        create_schema(conn)
        existing = conn.execute("SELECT COUNT(*) FROM compresseurs").fetchone()[0]
        if existing > 0 and not force_reseed:
            seed_default_users(conn)
            conn.commit()
            return get_table_counts(conn)

        if force_reseed:
            conn.executescript(
                """
                DELETE FROM lignes_devis;
                DELETE FROM devis;
                DELETE FROM profils_recommandation;
                DELETE FROM utilisateurs;
                DELETE FROM clients;
                DELETE FROM pieces_detachees;
                DELETE FROM compresseurs;
                DELETE FROM interactions_chatbot;
                """
            )

        with zipfile.ZipFile(EXCEL_DATASET_PATH) as zf:
            comp_rows = _read_xlsx_sheet(zf, "xl/worksheets/sheet1.xml")
            cli_rows = _read_xlsx_sheet(zf, "xl/worksheets/sheet2.xml")
            prof_rows = _read_xlsx_sheet(zf, "xl/worksheets/sheet3.xml")
            dev_rows = _read_xlsx_sheet(zf, "xl/worksheets/sheet4.xml")

        # 1. Compresseurs (24)
        conn.executemany(
            """
            INSERT INTO compresseurs (
                id_compresseur, marque, modele, type_compresseur,
                puissance_kw, pression_max_bar, debit_m3_min,
                capacite_reservoir_l, description, utilisation_principale, prix_vente_mad
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    r[0], r[1], r[2], r[3],
                    float(r[4]), float(r[5]), round(float(r[6]), 3),
                    int(float(r[7])), r[8], r[9], float(r[10]),
                )
                for r in comp_rows[1:]
            ],
        )

        # 2. Pièces détachées & services (5)
        conn.executemany(
            """
            INSERT INTO pieces_detachees (
                id_piece, nom, categorie, compatibilite, description, prix_vente_mad, stock
            ) VALUES (:id_piece, :nom, :categorie, :compatibilite, :description, :prix_vente_mad, :stock)
            """,
            DEFAULT_PIECES_DETACHEES,
        )

        # 3. Clients (500)
        clients_data = []
        for idx, r in enumerate(cli_rows[1:], start=1):
            ice = f"00{1234560000 + idx:010d}42" if r[4] in ("Entreprise", "Professionnel") else ""
            clients_data.append((r[0], r[1], r[2], r[3], r[4], ice, r[5], r[6]))
        conn.executemany(
            """
            INSERT INTO clients (
                id_client, nom_entreprise, ville, secteur_activite, type_client, ice, telephone, email
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            clients_data,
        )

        # 4. Profils de recommandation (1 800)
        conn.executemany(
            """
            INSERT INTO profils_recommandation (
                id_profil, secteur_activite, utilisation_souhaitee, environnement_utilisation,
                heures_utilisation_par_jour, type_prefere, puissance_min_souhaitee_kw,
                pression_souhaitee_bar, debit_min_souhaite_m3_min, budget_max_mad,
                id_compresseur_recommande, prix_compresseur_recommande_mad, source
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'dataset')
            """,
            [
                (
                    r[0], r[1], r[2], r[3],
                    int(float(r[4])), r[5], float(r[6]),
                    float(r[7]), float(r[8]), float(r[9]),
                    r[10], float(r[11]),
                )
                for r in prof_rows[1:]
            ],
        )

        # 5. Devis (1 800) + 6. Lignes de devis
        comp_names = {
            r[0]: f"{r[1]} {r[2]} ({r[3]})"
            for r in comp_rows[1:]
        }
        devis_batch = []
        lignes_batch = []
        for idx, r in enumerate(dev_rows[1:], start=1):
            prix_ht = float(r[8])
            tva = round(prix_ht * 0.20, 2)
            ttc = round(prix_ht + tva, 2)
            num = f"AP-2026-{idx:04d}"
            devis_batch.append(
                (
                    r[0], num, r[1], r[2], r[3], r[4],
                    float(r[5]), r[6], r[7], prix_ht,
                    prix_ht, tva, ttc, r[9], r[10],
                )
            )
            lignes_batch.append(
                (r[0], comp_names.get(r[6], r[6]), 1, prix_ht, prix_ht)
            )

        conn.executemany(
            """
            INSERT INTO devis (
                id_devis, numero_devis, date_demande, id_client, id_profil,
                utilisation_souhaitee, budget_client_mad, id_compresseur_propose,
                description_compresseur_proposee, prix_propose_mad,
                total_ht_mad, tva_mad, total_ttc_mad, statut_devis, commentaire_client
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            devis_batch,
        )
        conn.executemany(
            """
            INSERT INTO lignes_devis (id_devis, designation, quantite, prix_unitaire_mad, total_ligne_mad)
            VALUES (?, ?, ?, ?, ?)
            """,
            lignes_batch,
        )

        # 7. Quelques interactions chatbot initiales pour alimenter le suivi
        conn.executemany(
            """
            INSERT INTO interactions_chatbot (
                message_utilisateur, message_normalise, intention_detectee,
                confiance, est_repli, reponse_bot, langue
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    "Bonjour, c quoi la difrence entre compreseur a piston et a vis ?",
                    "bonjour c quoi la difrence entre compreseur a piston et a vis",
                    "comparaison_types",
                    0.94,
                    0,
                    "Le compresseur à piston convient aux ateliers et usages intermittents (prix abordable). Le compresseur à vis est conçu pour un fonctionnement continu en industrie : plus silencieux et plus durable.",
                    "fr",
                ),
                (
                    "vous livrez a casablanka ?",
                    "vous livrez a casablanka",
                    "livraison",
                    0.91,
                    0,
                    "Oui, nous livrons dans tout le Maroc (Casablanca, Rabat, Tanger, Agadir, Marrakech, Fès...). Délais : 24 à 72h pour les pièces et 3 à 7 jours pour les compresseurs.",
                    "fr",
                ),
            ],
        )

        seed_default_users(conn)
        conn.commit()
        return get_table_counts(conn)
    finally:
        conn.close()


def seed_default_users(conn: sqlite3.Connection) -> None:
    """Crée l'administrateur Amine et un compte client de démonstration si absents."""
    admin_exists = conn.execute(
        "SELECT id_user FROM utilisateurs WHERE LOWER(email) = ?", ("amine@airpro-maroc.ma",)
    ).fetchone()
    if not admin_exists:
        conn.execute(
            """
            INSERT INTO utilisateurs (nom_complet, email, password_hash, role, id_client)
            VALUES (?, ?, ?, 'admin', NULL)
            """,
            ("Amine", "amine@airpro-maroc.ma", generate_password_hash("Amine@2026")),
        )

    client_exists = conn.execute(
        "SELECT id_user FROM utilisateurs WHERE LOWER(email) = ?", ("client@garage-atlas.ma",)
    ).fetchone()
    if not client_exists:
        id_client = next_sequential_id(conn, "clients", "id_client", "CLI", 4)
        conn.execute(
            """
            INSERT INTO clients (id_client, nom_entreprise, ville, secteur_activite, type_client, ice, telephone, email)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                id_client,
                "Garage Atlas SARL",
                "Casablanca",
                "Garage automobile",
                "Entreprise",
                "001234567890120",
                "+212600112233",
                "client@garage-atlas.ma",
            ),
        )
        conn.execute(
            """
            INSERT INTO utilisateurs (nom_complet, email, password_hash, role, id_client)
            VALUES (?, ?, ?, 'client', ?)
            """,
            ("Garage Atlas SARL", "client@garage-atlas.ma", generate_password_hash("Client@2026"), id_client),
        )


def register_client_user(
    conn: sqlite3.Connection,
    nom_complet: str,
    email: str,
    password: str,
    ville: str = "Casablanca",
    secteur_activite: str = "Atelier mécanique",
    type_client: str = "Entreprise",
    ice: str = "",
    telephone: str = "",
) -> dict[str, Any]:
    """Inscrit un nouveau client et enregistre son profil client + compte utilisateur."""
    clean_email = email.strip().lower()
    if conn.execute("SELECT 1 FROM utilisateurs WHERE LOWER(email) = ?", (clean_email,)).fetchone():
        raise ValueError("Un compte avec cet email existe déjà.")

    id_client = next_sequential_id(conn, "clients", "id_client", "CLI", 4)
    conn.execute(
        """
        INSERT INTO clients (id_client, nom_entreprise, ville, secteur_activite, type_client, ice, telephone, email)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            id_client,
            nom_complet.strip(),
            ville.strip() or "Casablanca",
            secteur_activite.strip() or "Atelier mécanique",
            type_client if type_client in ("Entreprise", "Particulier", "Professionnel") else "Entreprise",
            ice.strip() if type_client != "Particulier" else "",
            telephone.strip(),
            clean_email,
        ),
    )
    cur = conn.execute(
        """
        INSERT INTO utilisateurs (nom_complet, email, password_hash, role, id_client)
        VALUES (?, ?, ?, 'client', ?)
        """,
        (nom_complet.strip(), clean_email, generate_password_hash(password), id_client),
    )
    conn.commit()
    return get_user_by_id(conn, cur.lastrowid)


def authenticate_user(conn: sqlite3.Connection, identifier: str, password: str) -> dict[str, Any] | None:
    """Vérifie email (ou nom 'Amine') et mot de passe, retourne l'utilisateur sans hash."""
    clean = identifier.strip().lower()
    row = conn.execute(
        """
        SELECT u.*, c.nom_entreprise, c.ville, c.secteur_activite, c.type_client, c.ice, c.telephone
        FROM utilisateurs u
        LEFT JOIN clients c ON u.id_client = c.id_client
        WHERE LOWER(u.email) = ? OR (u.role = 'admin' AND LOWER(u.nom_complet) = ?)
        """,
        (clean, clean),
    ).fetchone()
    if not row or not check_password_hash(row["password_hash"], password):
        return None
    user = dict(row)
    user.pop("password_hash", None)
    return user


def get_user_by_id(conn: sqlite3.Connection, user_id: int) -> dict[str, Any] | None:
    """Retourne les informations publiques d'un utilisateur connecté."""
    row = conn.execute(
        """
        SELECT u.id_user, u.nom_complet, u.email, u.role, u.id_client, u.created_at,
               c.nom_entreprise, c.ville, c.secteur_activite, c.type_client, c.ice, c.telephone
        FROM utilisateurs u
        LEFT JOIN clients c ON u.id_client = c.id_client
        WHERE u.id_user = ?
        """,
        (user_id,),
    ).fetchone()
    return dict(row) if row else None


def get_table_counts(conn: sqlite3.Connection) -> dict[str, int]:
    """Retourne le nombre de lignes des tables."""
    tables = [
        "compresseurs",
        "pieces_detachees",
        "clients",
        "utilisateurs",
        "profils_recommandation",
        "devis",
        "lignes_devis",
        "interactions_chatbot",
    ]
    return {
        t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        for t in tables
    }


def next_sequential_id(conn: sqlite3.Connection, table: str, id_col: str, prefix: str, width: int = 4) -> str:
    """Génère le prochain identifiant séquentiel (ex: PROF1801, DEV1801, CLI0501)."""
    row = conn.execute(
        f"SELECT {id_col} FROM {table} WHERE {id_col} LIKE ? ORDER BY LENGTH({id_col}) DESC, {id_col} DESC LIMIT 1",
        (f"{prefix}%",),
    ).fetchone()
    if not row:
        return f"{prefix}{1:0{width}d}"
    suffix = row[0][len(prefix):]
    try:
        num = int(suffix) + 1
    except ValueError:
        num = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] + 1
    return f"{prefix}{num:0{width}d}"


def create_client_and_devis(
    conn: sqlite3.Connection,
    client_payload: dict[str, Any],
    compresseur_id: str,
    lignes: list[dict[str, Any]],
    utilisation: str = "Demande personnalisée",
    budget: float = 0.0,
    id_profil: str | None = None,
    commentaire: str = "",
    id_user: int | None = None,
) -> dict[str, Any]:
    """Enregistre un client (ou réutilise un existant) et crée un devis + ses lignes."""
    comp = conn.execute(
        "SELECT * FROM compresseurs WHERE id_compresseur = ?", (compresseur_id,)
    ).fetchone()
    if not comp:
        raise ValueError(f"Compresseur introuvable: {compresseur_id}")

    id_client = client_payload.get("id_client")
    if not id_client:
        id_client = next_sequential_id(conn, "clients", "id_client", "CLI", 4)
        conn.execute(
            """
            INSERT INTO clients (id_client, nom_entreprise, ville, secteur_activite, type_client, ice, telephone, email)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                id_client,
                client_payload.get("nom_entreprise", "Client AirPro"),
                client_payload.get("ville", "Casablanca"),
                client_payload.get("secteur_activite", "Industrie"),
                client_payload.get("type_client", "Entreprise"),
                client_payload.get("ice", ""),
                client_payload.get("telephone", ""),
                client_payload.get("email", ""),
            ),
        )

    id_devis = next_sequential_id(conn, "devis", "id_devis", "DEV", 4)
    count_dev = conn.execute("SELECT COUNT(*) FROM devis").fetchone()[0] + 1
    year = datetime.now().year
    numero_devis = f"AP-{year}-{count_dev:04d}"
    date_demande = datetime.now().strftime("%Y-%m-%d")

    normalized_lines = []
    total_ht = 0.0
    for item in lignes:
        qty = max(1, int(item.get("quantite", 1)))
        pu = float(item.get("prix_unitaire_mad", 0))
        line_total = round(qty * pu, 2)
        total_ht += line_total
        normalized_lines.append((id_devis, item["designation"], qty, pu, line_total))

    total_ht = round(total_ht, 2)
    tva = round(total_ht * 0.20, 2)
    total_ttc = round(total_ht + tva, 2)
    pdf_filename = f"devis_{numero_devis}.pdf"

    conn.execute(
        """
        INSERT INTO devis (
            id_devis, numero_devis, date_demande, id_client, id_profil, id_user,
            utilisation_souhaitee, budget_client_mad, id_compresseur_propose,
            description_compresseur_proposee, prix_propose_mad,
            total_ht_mad, tva_mad, total_ttc_mad, statut_devis, commentaire_client, pdf_filename
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            id_devis, numero_devis, date_demande, id_client, id_profil, id_user,
            utilisation, budget, comp["id_compresseur"],
            comp["description"], comp["prix_vente_mad"],
            total_ht, tva, total_ttc, "Envoyé", commentaire, pdf_filename,
        ),
    )
    conn.executemany(
        """
        INSERT INTO lignes_devis (id_devis, designation, quantite, prix_unitaire_mad, total_ligne_mad)
        VALUES (?, ?, ?, ?, ?)
        """,
        normalized_lines,
    )
    conn.commit()
    return {
        "id_devis": id_devis,
        "numero_devis": numero_devis,
        "id_client": id_client,
        "total_ht_mad": total_ht,
        "tva_mad": tva,
        "total_ttc_mad": total_ttc,
        "pdf_filename": pdf_filename,
    }


if __name__ == "__main__":
    counts = init_db(force_reseed=True)
    print("Base SQLite initialisée :", counts)

