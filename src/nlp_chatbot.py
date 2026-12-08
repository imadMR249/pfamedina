"""Chatbot NLP (TF-IDF n-grammes de caractères + Régression Logistique) pour AIRPRO MAROC."""

from __future__ import annotations

import json
import random
import re
import time
import unicodedata
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline

from config import (
    CHATBOT_CONFIDENCE_THRESHOLD,
    CHATBOT_DATASET_PATH,
    CHATBOT_MODEL_PATH,
    COMPANY_INFO,
    DATA_DIR,
    DB_PATH,
    MODELS_DIR,
)
from src.db import get_connection

SEED_INTENTS: dict[str, list[str]] = {
    "salutation": [
        "bonjour",
        "bonsoir",
        "salut l'equipe",
        "salam alaykum",
        "bonjour assistant airpro",
        "hello pouvez vous m'aider",
        "salam cv labas",
        "marhaba bghit ma3loumat",
        "bonjour je cherche des renseignements",
        "coucou besoin d'aide",
        "bonsoir monsieur",
        "salut",
        "bonjour airpro maroc",
        "hey salut",
        "salam je veux des infos",
    ],
    "comparaison_types": [
        "quelle est la difference entre un compresseur a piston et a vis",
        "c quoi la difference entre piston et vis",
        "comparaison compresseur a vis vs compresseur a piston",
        "pourquoi choisir un compresseur a vis plutot que piston",
        "avantage compresseur sans huile oil free",
        "difference entre compresseur fixe et mobile diesel",
        "lequel est plus silencieux piston ou vis",
        "compresseur pour fonctionnement continu 24h",
        "quelle technologie dure plus longtemps",
        "piston ou a vis pour un atelier",
        "difference compresseur lubrifie et sans huile",
        "pourquoi prendre un compresseur mobile de chantier",
        "quel type pour usage intermittent",
        "comparatif entre vis fixe et piston",
        "c est quoi un compresseur sans huile agroalimentaire",
    ],
    "recommandation_besoin": [
        "quel compresseur choisir pour un garage automobile",
        "je cherche un compresseur pour carrosserie et peinture",
        "quel modele pour une menuiserie poussiereuse",
        "recommandation compresseur pour chantier btp sablage",
        "compresseur adapte pour usine agroalimentaire ou pharma",
        "j ai besoin de 600 l/min a 10 bar que conseillez vous",
        "quel compresseur pour cles a chocs et outils pneumatiques",
        "aider moi a choisir le bon compresseur",
        "quel debit faut il pour cabine de peinture",
        "mon budget est de 15000 mad quel modele prendre",
        "machine adaptee pour petite industrie 8h par jour",
        "pouvez vous me recommander un modele abac ou atlas copco",
        "besoin d air comprime pour ligne d assemblage",
        "quel compresseur 200l ou 500l pour atelier mecanique",
        "conseil achat compresseur professionnel",
    ],
    "prix_budget": [
        "quel est le prix d un compresseur a piston 200l",
        "combien coute un compresseur a vis 7.5 kw",
        "vos tarifs en dirhams mad s il vous plait",
        "quel est le prix du kit filtre et huile",
        "combien coute l installation et mise en service",
        "avez vous des compresseurs a moins de 10000 mad",
        "grille tarifaire du catalogue airpro",
        "prix moyen compresseur atlas copco ou kaeser",
        "c est combien la tva sur les compresseurs",
        "quel est le cout d un compresseur mobile diesel",
        "budget minimum pour un compresseur de garage",
        "prix compresseur 50l ou 100l",
        "est ce que les prix sont en ht ou ttc",
        "tarif abac fiac ingersoll rand",
        "combien faut il prevoir pour un compresseur industriel",
    ],
    "demande_devis": [
        "oui genere moi un devis",
        "je veux obtenir un devis pdf",
        "pouvez vous me preparer un devis",
        "creer un devis pour mon entreprise avec ice",
        "envoyer une offre de prix proforma",
        "je souhaite commander et avoir un devis officiel",
        "faire un devis pour compresseur a piston 200l",
        "telecharger le devis en pdf",
        "oui je veux un devis s il vous plait",
        "generer facture proforma pour garage",
        "demande de devis personnalise",
        "etablir un devis avec installation",
        "je voudrais un chiffrage complet",
        "preparer un devis ttc",
        "oui merci fais moi le devis",
    ],
    "livraison": [
        "vous livrez a casablanca",
        "faites vous la livraison partout au maroc",
        "quels sont les delais de livraison pour rabat ou tanger",
        "livrez vous a agadir marrakech fes oujda",
        "combien de temps pour recevoir les pieces de rechange",
        "comment se passe le transport et la livraison",
        "est ce que vous livrez sur chantier btp",
        "frais de livraison pour el jadida ou meknes",
        "delai d expedition des compresseurs en stock",
        "livraison sous 24h 72h possible",
        "pouvons nous recuperer le materiel a casablanca",
        "expedition vers kenitra et tetouan",
        "quand arrive ma commande",
        "zone de livraison au maroc",
        "transporteur et mise en route sur site",
    ],
    "maintenance_pieces": [
        "vendez vous des pieces de rechange et filtres",
        "comment entretenir un compresseur a piston ou a vis",
        "quelle est la garantie sur vos compresseurs",
        "avez vous du stock de kit filtre plus huile",
        "service apres vente sav et maintenance",
        "frequence de vidange et purge des condensats",
        "je cherche un separateur air huile et filtre aspiration",
        "proposez vous un contrat de maintenance annuel",
        "reparation et depannage compresseur en panne",
        "disponibilite des pieces detachees abac fiac atlas copco",
        "avez vous des secheurs d air frigorifiques",
        "entretien periodique apres combien d heures",
        "qui fait la mise en service technique",
        "garantie constructeur et intervention technicien",
        "ou acheter huile compresseur et filtre",
    ],
    "contact_horaires": [
        "quelle est votre adresse a casablanca",
        "quel est votre numero de telephone",
        "donnez moi votre email de contact",
        "quels sont vos horaires d ouverture",
        "quel est votre numero ice et rc",
        "comment contacter le service commercial",
        "etes vous ouverts le samedi",
        "ou se trouve votre showroom ou entrepot",
        "coordonnees de la societe airpro maroc",
        "puis je appeler un conseiller technique",
        "adresse sidi bernoussi casablanca",
        "horaires de travail en semaine",
        "email pour envoyer notre bon de commande",
        "telephone whatsapp service client",
        "informations legales entreprise airpro",
    ],
    "remerciement_au_revoir": [
        "merci beaucoup pour votre aide",
        "parfait c est tres clair merci",
        "shoukran jazilan",
        "super merci a bientot",
        "au revoir bonne journee",
        "merci pour les explications",
        "c est note merci bien",
        "parfait bonne continuation",
        "top merci beaucoup",
        "merci a vous",
        "bonne soiree au revoir",
        "d accord merci pour tout",
        "tres bien merci assistant",
        "ok super merci",
        "a plus tard merci",
    ],
}

INTENT_RESPONSES_FR: dict[str, str] = {
    "salutation": (
        "Bonjour ! Bienvenue chez AIRPRO MAROC. Je peux comparer les compresseurs (piston, vis, mobile, sans huile), "
        "estimer les prix, vérifier la livraison au Maroc ou générer un devis PDF."
    ),
    "comparaison_types": (
        "Le compresseur à piston convient aux ateliers et usages intermittents (prix abordable). "
        "Le compresseur à vis est conçu pour un fonctionnement continu en industrie : plus silencieux et plus durable. "
        "Les modèles sans huile ciblent l'agroalimentaire/pharma et les mobiles diesel les chantiers BTP."
    ),
    "recommandation_besoin": (
        "Pour une recommandation précise selon votre secteur, débit (L/min), pression (bar) et budget, "
        "utilisez notre moteur Random Forest dans l'onglet Recommandation (précision > 93 % sur la technologie). "
        "Par exemple : garage/peinture -> piston 200L (6 400–15 800 MAD) ; industrie continue -> vis fixe 7,5–22 kW."
    ),
    "prix_budget": (
        "Nos compresseurs démarrent à 3 200 MAD HT (piston 24L), 6 500–15 800 MAD HT pour les ateliers/garages (100L–270L), "
        "et 31 500–215 000 MAD HT pour les gammes à vis et mobiles. Kit filtre + huile : 390 MAD HT ; installation : 900 MAD HT (TVA 20 %)."
    ),
    "demande_devis": (
        "Parfait ! Votre devis est prêt : vous pouvez le télécharger ci-dessous ou le personnaliser dans l'onglet Devis (avec ICE entreprise)."
    ),
    "livraison": (
        "Oui, nous livrons dans tout le Maroc (Casablanca, Rabat, Tanger, Agadir, Marrakech, Fès, Oujda...). "
        "Les délais dépendent du produit : 24 à 72 h pour les pièces de rechange et 3 à 7 jours ouvrés pour les compresseurs. Souhaitez-vous un devis ?"
    ),
    "maintenance_pieces": (
        "Nous fournissons les pièces détachées d'origine (kit filtre + huile à 390 MAD, séparateurs air/huile, filtres d'aspiration, sécheurs) "
        "ainsi que l'installation/mise en service (900 MAD) et les contrats de maintenance préventive partout au Maroc."
    ),
    "contact_horaires": (
        f"{COMPANY_INFO['name']} — {COMPANY_INFO['address']}. "
        f"Tél : {COMPANY_INFO['phone']} | Email : {COMPANY_INFO['email']} | ICE : {COMPANY_INFO['ice']}. "
        "Ouvert du lundi au vendredi (8h30–18h00) et samedi matin (9h00–13h00)."
    ),
    "remerciement_au_revoir": (
        "Avec plaisir ! N'hésitez pas à revenir vers Assistant AirPro ou à consulter le catalogue et le générateur de devis PDF. Bonne journée !"
    ),
}

INTENT_RESPONSES_AR: dict[str, str] = {
    "salutation": "مرحباً بكم في AIRPRO MAROC ! يمكنني مساعدتكم في اختيار الضاغط المناسب، مقارنة الأنواع، معرفة الأسعار، التوصيل أو إنشاء عرض سعر PDF.",
    "comparaison_types": "ضاغط المكبس (Piston) مناسب للورشات والاستعمال المتقطع بسعر اقتصادي، بينما الضاغط اللولبي (À vis) مخصص للعمل المستمر في المصانع بهدوء وكفاءة عالية.",
    "recommandation_besoin": "للحصول على توصية دقيقة حسب نشاطكم والميزانية والضغط المطلوب، يمكنكم استخدام محرك الذكاء الاصطناعي في صفحة التوصية.",
    "prix_budget": "تبدأ الأسعار من 3,200 درهم للورشات الصغيرة، و6,500 إلى 15,800 درهم لورشات الميكانيك، ومن 31,500 درهم للضواغط الصناعية (دون احتساب الضريبة 20%).",
    "demande_devis": "ممتاز! تم إعداد عرض السعر الخاص بكم ويمكنكم تحميله بصيغة PDF مباشرة أو تعديله من صفحة Devis.",
    "livraison": "نعم، نوفر التوصيل لجميع مدن المغرب (الدار البيضاء، الرباط، طنجة، أكادير، مراكش، فاس...). المدة: 24 إلى 72 ساعة لقطع الغيار و3 إلى 7 أيام للضواغط.",
    "maintenance_pieces": "نوفر جميع قطع الغيار (مجموعة الفلتر والزيت بـ 390 درهم) وخدمة التركيب والتشغيل (900 درهم) مع الصيانة والضمان.",
    "contact_horaires": f"العنوان: {COMPANY_INFO['address']} | الهاتف: {COMPANY_INFO['phone']} | البريد: {COMPANY_INFO['email']}.",
    "remerciement_au_revoir": "على الرحب والسعة! نحن رهن إشارتكم دائماً في AIRPRO MAROC.",
}

FALLBACK_FR = (
    "Je ne suis pas certain de bien comprendre votre demande (confiance inférieure au seuil). "
    "Vous pouvez me poser une question sur les types de compresseurs (piston/vis), les prix, la livraison au Maroc, "
    "les pièces détachées ou demander un devis PDF."
)
FALLBACK_AR = (
    "عذراً، لم أفهم طلبكم بدقة. يمكنكم سؤالي عن أنواع الضواغط، الأسعار، التوصيل بالمغرب، قطع الغيار أو طلب عرض سعر PDF."
)


def normalize_text(text: str) -> str:
    """Prétraitement : minuscules, suppression des accents et ponctuation superflue."""
    text = text.lower().strip()
    text = "".join(
        ch
        for ch in unicodedata.normalize("NFD", text)
        if unicodedata.category(ch) != "Mn"
    )
    text = re.sub(r"[^a-z0-9\u0600-\u06ff\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _inject_typo(phrase: str, rng: random.Random) -> str:
    """Introduit des fautes de frappe réalistes (omission, transposition, doublon, phonétique)."""
    words = phrase.split()
    if not words:
        return phrase
    idx = rng.randrange(len(words))
    w = words[idx]
    if len(w) <= 3:
        return phrase

    mode = rng.choice(["drop", "swap", "replace_ph", "double"])
    pos = rng.randint(1, len(w) - 2)
    if mode == "drop":
        w2 = w[:pos] + w[pos + 1 :]
    elif mode == "swap":
        w2 = w[:pos] + w[pos + 1] + w[pos] + w[pos + 2 :]
    elif mode == "double":
        w2 = w[:pos] + w[pos] + w[pos:]
    else:
        w2 = w.replace("qu", "k").replace("ph", "f").replace("ss", "s").replace("ca", "ka")
        if w2 == w:
            w2 = w[:pos] + w[pos + 1 :]
    words[idx] = w2
    return " ".join(words)


def build_augmented_dataset(output_path: Path = CHATBOT_DATASET_PATH) -> list[dict[str, str]]:
    """Construit et sauvegarde un jeu de données augmenté (~460+ phrases avec fautes réalistes)."""
    rng = random.Random(42)
    prefixes = ["", "svp ", "stp ", "bonjour ", "dites moi ", "est ce que ", ""]
    suffixes = ["", " ?", " svp", " au maroc", " merci", ""]
    records: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    for intent, seeds in SEED_INTENTS.items():
        for seed in seeds:
            norm = normalize_text(seed)
            if (norm, intent) not in seen:
                seen.add((norm, intent))
                records.append({"text": seed, "intent": intent})

        # Augmentations contrôlées pour atteindre ~52 phrases par intention (~468 total)
        attempts = 0
        count_for_intent = sum(1 for r in records if r["intent"] == intent)
        while count_for_intent < 52 and attempts < 400:
            attempts += 1
            base = rng.choice(seeds)
            variant = f"{rng.choice(prefixes)}{base}{rng.choice(suffixes)}".strip()
            if rng.random() < 0.72:
                variant = _inject_typo(variant, rng)
            norm = normalize_text(variant)
            if norm and (norm, intent) not in seen:
                seen.add((norm, intent))
                records.append({"text": variant, "intent": intent})
                count_for_intent += 1

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    return records


def train_chatbot(
    dataset_path: Path = CHATBOT_DATASET_PATH,
    model_path: Path = CHATBOT_MODEL_PATH,
) -> dict[str, Any]:
    """Entraîne TF-IDF (char_wb n-grammes) + Régression Logistique avec validation croisée."""
    records = build_augmented_dataset(dataset_path)
    texts = [normalize_text(r["text"]) for r in records]
    labels = [r["intent"] for r in records]

    pipeline = Pipeline(
        steps=[
            (
                "tfidf",
                TfidfVectorizer(
                    analyzer="char_wb",
                    ngram_range=(2, 5),
                    min_df=1,
                    sublinear_tf=True,
                ),
            ),
            (
                "clf",
                LogisticRegression(
                    C=3.2,
                    max_iter=1000,
                    class_weight="balanced",
                    random_state=42,
                ),
            ),
        ]
    )

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(pipeline, texts, labels, cv=cv)
    pipeline.fit(texts, labels)

    metrics = {
        "n_phrases": len(records),
        "n_intents": len(SEED_INTENTS),
        "cv_accuracy": round(float(cv_scores.mean()) * 100, 1),
        "cv_std": round(float(cv_scores.std()) * 100, 1),
        "threshold": CHATBOT_CONFIDENCE_THRESHOLD,
    }

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": pipeline, "metrics": metrics}, model_path)
    return metrics


class ChatbotService:
    """Service NLP d'inférence avec trace complète du pipeline et journalisation SQLite."""

    def __init__(self, model_path: Path = CHATBOT_MODEL_PATH, db_path: Path = DB_PATH):
        self.model_path = model_path
        self.db_path = db_path
        self._artifact: dict[str, Any] | None = None

    def load(self) -> dict[str, Any]:
        if self._artifact is None:
            if not self.model_path.exists():
                train_chatbot(CHATBOT_DATASET_PATH, self.model_path)
            self._artifact = joblib.load(self.model_path)
        return self._artifact

    def get_metrics(self) -> dict[str, Any]:
        return self.load()["metrics"]

    def predict(
        self,
        message: str,
        lang: str = "fr",
        threshold: float = CHATBOT_CONFIDENCE_THRESHOLD,
        log_interaction: bool = True,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        artifact = self.load()
        pipeline: Pipeline = artifact["pipeline"]
        metrics = artifact["metrics"]

        normalized = normalize_text(message)
        if not normalized:
            return {
                "message": message,
                "normalized": "",
                "intent": "repli",
                "confidence": 0.0,
                "is_fallback": True,
                "response": FALLBACK_AR if lang == "ar" else FALLBACK_FR,
                "pipeline_trace": {
                    "raw": message,
                    "preprocessed": "",
                    "ngram_count": 0,
                    "cv_accuracy": metrics["cv_accuracy"],
                    "threshold": threshold,
                    "is_fallback": True,
                },
                "action": None,
                "latency_ms": 0.5,
            }

        tfidf: TfidfVectorizer = pipeline.named_steps["tfidf"]
        vec = tfidf.transform([normalized])
        probs = pipeline.predict_proba([normalized])[0]
        classes = pipeline.classes_
        best_idx = int(np.argmax(probs))
        intent = str(classes[best_idx])
        confidence = round(float(probs[best_idx]), 2)
        is_fallback = confidence < threshold

        if is_fallback:
            response_text = FALLBACK_AR if lang == "ar" else FALLBACK_FR
            detected_label = "repli"
        else:
            detected_label = intent
            responses = INTENT_RESPONSES_AR if lang == "ar" else INTENT_RESPONSES_FR
            response_text = responses.get(intent, FALLBACK_FR)

        if log_interaction:
            conn = get_connection(self.db_path)
            try:
                conn.execute(
                    """
                    INSERT INTO interactions_chatbot (
                        message_utilisateur, message_normalise, intention_detectee,
                        confiance, est_repli, reponse_bot, langue
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        message,
                        normalized,
                        detected_label,
                        confidence,
                        1 if is_fallback else 0,
                        response_text,
                        lang,
                    ),
                )
                conn.commit()
            finally:
                conn.close()

        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
        top3 = sorted(
            [
                {"intent": str(c), "score": round(float(p), 3)}
                for c, p in zip(classes, probs)
            ],
            key=lambda x: x["score"],
            reverse=True,
        )[:3]

        return {
            "message": message,
            "normalized": normalized,
            "intent": detected_label,
            "confidence": confidence,
            "is_fallback": is_fallback,
            "response": response_text,
            "top_intents": top3,
            "pipeline_trace": {
                "raw": message,
                "preprocessed": normalized,
                "ngram_count": int(vec.nnz),
                "cv_accuracy": metrics["cv_accuracy"],
                "threshold": threshold,
                "is_fallback": is_fallback,
            },
            "action": "generate_devis" if (not is_fallback and intent == "demande_devis") else None,
            "latency_ms": elapsed_ms,
        }


if __name__ == "__main__":
    m = train_chatbot()
    print("Trained chatbot:", m)
