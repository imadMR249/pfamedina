"""Configuration centralisée pour la plateforme AIRPRO MAROC."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
SECRET_KEY = os.environ.get("AIRPRO_SECRET_KEY", "airpro-maroc-pfa-2026-secret-key")
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
GENERATED_DEVIS_DIR = BASE_DIR / "generated_devis"
CHARTS_DIR = BASE_DIR / "static" / "img" / "charts"

EXCEL_DATASET_PATH = BASE_DIR / "dataset_compresseurs_PFA_descriptions_enrichies.xlsx"
DB_PATH = DATA_DIR / "airpro.db"

RECOMMENDER_MODEL_PATH = MODELS_DIR / "recommandation_rf.joblib"
CHATBOT_MODEL_PATH = MODELS_DIR / "chatbot_nlp.joblib"
CHATBOT_DATASET_PATH = DATA_DIR / "chatbot_dataset.json"

TVA_RATE = 0.20
CHATBOT_CONFIDENCE_THRESHOLD = 0.35

COMPANY_INFO = {
    "name": "AIRPRO MAROC",
    "subtitle": "Vente • Installation • Maintenance",
    "address": "Zone Industrielle Sidi Bernoussi, Lot 42, Casablanca, Maroc",
    "phone": "+212 522 35 48 90",
    "email": "contact@airpro-maroc.ma",
    "ice": "002948175000048",
    "rc": "RC 418920 Casablanca",
    "validity_days": 30,
}
