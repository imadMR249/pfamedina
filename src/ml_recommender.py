"""Moteur de recommandation par Machine Learning (Random Forest) pour AIRPRO MAROC."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from config import DB_PATH, MODELS_DIR, RECOMMENDER_MODEL_PATH
from src.db import get_connection

CAT_COLS = [
    "secteur_activite",
    "utilisation_souhaitee",
    "environnement_utilisation",
    "type_prefere",
]
NUM_COLS = [
    "heures_utilisation_par_jour",
    "puissance_min_souhaitee_kw",
    "pression_souhaitee_bar",
    "debit_min_souhaite_m3_min",
    "budget_max_mad",
]


def _build_pipeline(n_estimators: int = 300, max_depth: int | None = 16) -> Pipeline:
    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), CAT_COLS),
            ("num", "passthrough", NUM_COLS),
        ]
    )
    return Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "rf",
                RandomForestClassifier(
                    n_estimators=n_estimators,
                    max_depth=max_depth,
                    min_samples_leaf=2,
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )


def train_recommender(
    db_path: Path = DB_PATH, model_path: Path = RECOMMENDER_MODEL_PATH
) -> dict[str, Any]:
    """Entraîne deux classifieurs Random Forest (technologie + modèle exact) et sauvegarde en .joblib."""
    conn = get_connection(db_path)
    try:
        prof_df = pd.read_sql_query(
            """
            SELECT p.*, c.type_compresseur
            FROM profils_recommandation p
            JOIN compresseurs c ON p.id_compresseur_recommande = c.id_compresseur
            """,
            conn,
        )
        comp_df = pd.read_sql_query("SELECT * FROM compresseurs", conn)
    finally:
        conn.close()

    X = prof_df[CAT_COLS + NUM_COLS]
    y_type = prof_df["type_compresseur"]
    y_model = prof_df["id_compresseur_recommande"]

    # Stage 1 : Random Forest sur la catégorie / technologie de compresseur
    X_tr, X_te, y_tr_t, y_te_t = train_test_split(
        X, y_type, test_size=0.2, random_state=42, stratify=y_type
    )
    type_pipe = _build_pipeline(n_estimators=250, max_depth=14)
    type_pipe.fit(X_tr, y_tr_t)
    type_test_acc = float(type_pipe.score(X_te, y_te_t))
    cv_type = cross_val_score(
        type_pipe, X, y_type, cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    )
    type_pipe.fit(X, y_type)

    # Stage 2 : Random Forest sur l'identifiant du modèle exact
    X_tr_m, X_te_m, y_tr_m, y_te_m = train_test_split(
        X, y_model, test_size=0.2, random_state=42, stratify=y_model
    )
    model_pipe = _build_pipeline(n_estimators=350, max_depth=16)
    model_pipe.fit(X_tr_m, y_tr_m)
    probs_m = model_pipe.predict_proba(X_te_m)
    classes_m = model_pipe.classes_
    top1_acc = float((classes_m[np.argmax(probs_m, axis=1)] == y_te_m.values).mean())
    top3_idx = np.argsort(probs_m, axis=1)[:, -3:]
    top3_acc = float(
        np.mean([y_te_m.values[i] in classes_m[top3_idx[i]] for i in range(len(y_te_m))])
    )
    model_pipe.fit(X, y_model)

    # Importance des variables
    ohe = type_pipe.named_steps["preprocessor"].named_transformers_["cat"]
    feature_names = list(ohe.get_feature_names_out(CAT_COLS)) + NUM_COLS
    importances = type_pipe.named_steps["rf"].feature_importances_
    top_features = sorted(
        [
            {"feature": name, "importance": round(float(imp), 4)}
            for name, imp in zip(feature_names, importances)
        ],
        key=lambda x: x["importance"],
        reverse=True,
    )[:8]

    metrics = {
        "n_samples": int(len(prof_df)),
        "n_models": int(y_model.nunique()),
        "type_test_accuracy": round(type_test_acc * 100, 1),
        "type_cv_accuracy": round(float(cv_type.mean()) * 100, 1),
        "model_top1_accuracy": round(top1_acc * 100, 1),
        "model_top3_accuracy": round(top3_acc * 100, 1),
        "top_features": top_features,
    }

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    artifact = {
        "type_pipeline": type_pipe,
        "model_pipeline": model_pipe,
        "metrics": metrics,
        "dropdown_options": {
            "secteurs": sorted(prof_df["secteur_activite"].unique().tolist()),
            "utilisations": sorted(prof_df["utilisation_souhaitee"].unique().tolist()),
            "environnements": sorted(prof_df["environnement_utilisation"].unique().tolist()),
            "types": sorted(comp_df["type_compresseur"].unique().tolist()),
        },
    }
    joblib.dump(artifact, model_path)
    return metrics


class RecommenderService:
    """Service d'inférence chargé en mémoire pour des prédictions < 1s."""

    def __init__(self, model_path: Path = RECOMMENDER_MODEL_PATH, db_path: Path = DB_PATH):
        self.model_path = model_path
        self.db_path = db_path
        self._artifact: dict[str, Any] | None = None

    def load(self) -> dict[str, Any]:
        if self._artifact is None:
            if not self.model_path.exists():
                train_recommender(self.db_path, self.model_path)
            self._artifact = joblib.load(self.model_path)
        return self._artifact

    def get_metrics(self) -> dict[str, Any]:
        return self.load()["metrics"]

    def get_options(self) -> dict[str, list[str]]:
        return self.load()["dropdown_options"]

    def recommend(self, profile: dict[str, Any], top_k: int = 3) -> dict[str, Any]:
        """Retourne le meilleur compresseur et les alternatives avec scores de confiance."""
        t0 = time.perf_counter()
        artifact = self.load()
        type_pipe: Pipeline = artifact["type_pipeline"]
        model_pipe: Pipeline = artifact["model_pipeline"]

        row = pd.DataFrame(
            [
                {
                    "secteur_activite": profile.get("secteur_activite", "Atelier mécanique"),
                    "utilisation_souhaitee": profile.get("utilisation_souhaitee", "Outils pneumatiques"),
                    "environnement_utilisation": profile.get("environnement_utilisation", "Intérieur"),
                    "type_prefere": profile.get("type_prefere", "À piston"),
                    "heures_utilisation_par_jour": float(profile.get("heures_utilisation_par_jour", 6)),
                    "puissance_min_souhaitee_kw": float(profile.get("puissance_min_souhaitee_kw", 3.0)),
                    "pression_souhaitee_bar": float(profile.get("pression_souhaitee_bar", 8.0)),
                    "debit_min_souhaite_m3_min": float(profile.get("debit_min_souhaite_m3_min", 0.6)),
                    "budget_max_mad": float(profile.get("budget_max_mad", 20000.0)),
                }
            ]
        )

        # Probabilités Random Forest par type et par modèle
        type_probs = dict(zip(type_pipe.classes_, type_pipe.predict_proba(row)[0]))
        model_probs = dict(zip(model_pipe.classes_, model_pipe.predict_proba(row)[0]))
        predicted_type = max(type_probs.items(), key=lambda kv: kv[1])[0]
        predicted_type_conf = round(float(type_probs[predicted_type]) * 100, 1)

        conn = get_connection(self.db_path)
        try:
            comp_rows = conn.execute("SELECT * FROM compresseurs").fetchall()
        finally:
            conn.close()

        budget = float(row["budget_max_mad"].iloc[0])
        req_kw = float(row["puissance_min_souhaitee_kw"].iloc[0])
        req_bar = float(row["pression_souhaitee_bar"].iloc[0])
        req_debit = float(row["debit_min_souhaite_m3_min"].iloc[0])
        preferred_type = str(row["type_prefere"].iloc[0])

        scored: list[dict[str, Any]] = []
        for comp in comp_rows:
            cid = comp["id_compresseur"]
            ctype = comp["type_compresseur"]
            rf_model_p = float(model_probs.get(cid, 0.01))
            rf_type_p = float(type_probs.get(ctype, 0.05))

            # Score technique normalisé (budget, puissance, débit, pression, préférence)
            budget_fit = 1.0 if comp["prix_vente_mad"] <= budget else max(0.15, budget / max(comp["prix_vente_mad"], 1.0))
            power_fit = 1.0 if comp["puissance_kw"] >= req_kw else max(0.3, comp["puissance_kw"] / max(req_kw, 0.1))
            flow_fit = 1.0 if comp["debit_m3_min"] >= req_debit else max(0.3, comp["debit_m3_min"] / max(req_debit, 0.1))
            pressure_fit = 1.0 if comp["pression_max_bar"] >= req_bar else max(0.4, comp["pression_max_bar"] / max(req_bar, 1.0))
            pref_bonus = 1.0 if (preferred_type == ctype or preferred_type == "Indifférent") else 0.72

            tech_score = 0.30 * budget_fit + 0.25 * power_fit + 0.25 * flow_fit + 0.20 * pressure_fit
            # Combinaison Random Forest (type + modèle) et adéquation technique
            raw_score = (0.45 * rf_type_p + 0.35 * min(1.0, rf_model_p * 2.2) + 0.20 * tech_score) * pref_bonus
            confidence_pct = round(min(98.5, max(35.0, raw_score * 100.0)), 1)

            item = dict(comp)
            item["confidence_pct"] = confidence_pct
            item["rf_model_prob_pct"] = round(rf_model_p * 100, 1)
            item["rf_type_prob_pct"] = round(rf_type_p * 100, 1)
            item["within_budget"] = bool(comp["prix_vente_mad"] <= budget)
            scored.append(item)

        scored.sort(key=lambda x: (x["confidence_pct"], x["within_budget"]), reverse=True)
        best = scored[0]
        alternatives = scored[1:top_k]
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

        return {
            "best": best,
            "alternatives": alternatives,
            "predicted_type": predicted_type,
            "predicted_type_confidence_pct": predicted_type_conf,
            "latency_ms": elapsed_ms,
            "model_metrics": artifact["metrics"],
        }


if __name__ == "__main__":
    m = train_recommender()
    print("Trained recommender:", m)
