# AIRPRO MAROC — Plateforme Web Intelligente de Vente et de Recommandation de Compresseurs d'Air

**Projet de Fin d'Année — Génie IA-Data (5ème année, Promotion 2026-2027)**  
Réalisé par : MARZOUK Imad & LOTFI Riyan Abdelkader — Encadré par Pr Adil CHERGUI

## Architecture du projet
- `app.py`, `config.py` : Application Flask (architecture en couches MVC)
- `src/db.py` : Base de données relationnelle SQLite (`data/airpro.db`, 7 tables : `compresseurs`, `pieces_detachees`, `clients`, `profils_recommandation`, `devis`, `lignes_devis`, `interactions_chatbot`) peuplée depuis `dataset_compresseurs_PFA_descriptions_enrichies.xlsx`
- `src/ml_recommender.py` : Moteur de recommandation **Random Forest** (`models/recommandation_rf.joblib`) entraîné sur 1 800 profils
- `src/nlp_chatbot.py` : Chatbot **NLP** (`TfidfVectorizer` n-grammes de caractères + `LogisticRegression`, `models/chatbot_nlp.joblib`) tolérant aux fautes de frappe avec mécanisme de repli et génération directe de devis PDF
- `src/pdf_generator.py` : Génération automatique de devis PDF avec **ReportLab** (`generated_devis/`)
- `src/analytics.py` : KPIs **pandas** et graphiques **Matplotlib** (`/api/charts/overview.png`)
- `routes/pages.py`, `routes/api.py` : Routes HTML Jinja2 + API REST JSON
- `templates/`, `static/` : Interface responsive bilingue **FR / عربي (RTL)**

## Installation & Exécution locale
```powershell
pip install -r requirements.txt
python -m src.db
python -m src.ml_recommender
python -m src.nlp_chatbot
python app.py
```
Ouvrir ensuite `http://127.0.0.1:5000` dans votre navigateur.

## Tests
```powershell
python -m unittest discover -s tests -v
```
