const TRANSLATIONS = {
  fr: {
    nav_accueil: "Accueil",
    nav_catalogue: "Catalogue",
    nav_recommandation: "Recommandation",
    nav_assistant: "Assistant IA",
    nav_devis: "Devis",
    nav_dashboard: "Dashboard",
    nav_login: "Connexion",
    nav_register: "Inscription",
    nav_logout: "Déconnexion",
    auth_login_title: "Connexion à votre espace",
    auth_register_title: "Créer un compte Client",
    hero_pill: "Plateforme intelligente · ML + NLP",
    hero_title_1: "Le compresseur d'air ",
    hero_title_accent: "adapté à votre besoin",
    hero_title_2: ", recommandé par l'IA",
    hero_subtitle: "Compresseurs à piston, à vis, fixes ou mobiles et pièces de rechange pour ateliers, garages, usines et chantiers.",
    btn_voir_catalogue: "Voir le catalogue",
    btn_obtenir_reco: "Obtenir une recommandation",
    kpi_precision_lbl: "précision du modèle",
    kpi_latence_lbl: "temps de réponse",
    kpi_lang_lbl: "interface bilingue",
    feat_cat_title: "Catalogue Filtrable",
    feat_cat_desc: "24 compresseurs industriels & pièces détachées avec fiches techniques enrichies.",
    feat_ml_title: "Recommandation ML",
    feat_ml_desc: "Algorithme Random Forest entraîné sur 1 800 profils clients marocains.",
    feat_nlp_title: "Chatbot NLP Tolérant",
    feat_nlp_desc: "TF-IDF + Régression Logistique gérant les fautes de frappe et la génération de devis.",
    feat_pdf_title: "Devis PDF Automatique",
    feat_pdf_desc: "Calcul HT/TVA 20%/TTC en dirhams et export ReportLab avec ICE entreprise.",
    cat_title: "Catalogue",
    cat_filters: "Filtres",
    cat_type: "Type",
    cat_budget: "Budget max (MAD)",
    cat_power: "Puissance",
    cat_apply: "Appliquer",
    cat_search_ph: "Rechercher un produit...",
    btn_demander_devis: "Demander devis",
    btn_details: "Détails",
    rec_profile_title: "Votre profil",
    rec_submit: "Obtenir ma recommandation",
    rec_best_badge: "Meilleure recommandation",
    rec_conf_label: "Score de confiance (Random Forest)",
    rec_alt_title: "Alternatives",
    rec_gen_pdf: "Générer le devis PDF",
    chat_title: "Assistant AirPro",
    chat_online: "en ligne",
    chat_send: "Envoyer",
    chat_ph: "Écrivez votre message...",
    nlp_title: "Pipeline NLP",
    devis_builder_title: "Configurer le devis",
    devis_generate_btn: "Enregistrer & Télécharger PDF",
    devis_history_title: "Devis récents",
    dash_title: "Dashboard Data Analytics",
    dash_demandes: "Demandes reçues",
    dash_devis: "Devis générés",
    dash_precision: "Précision recommandation",
    dash_latence: "Temps de réponse moyen",
    dash_by_day: "Demandes par jour",
    dash_by_type: "Répartition par type",
    dash_top_prod: "Top produits demandés",
    dash_matplotlib: "Vue analytique générée côté serveur (Matplotlib + Pandas)",
    fab_chat: "Assistant AirPro",
  },
  ar: {
    nav_accueil: "الرئيسية",
    nav_catalogue: "الكتالوج",
    nav_recommandation: "التوصية الذكية",
    nav_assistant: "المساعد الذكي",
    nav_devis: "عرض السعر",
    nav_dashboard: "لوحة القيادة",
    nav_login: "تسجيل الدخول",
    nav_register: "إنشاء حساب",
    nav_logout: "تسجيل الخروج",
    auth_login_title: "تسجيل الدخول إلى حسابك",
    auth_register_title: "إنشاء حساب عميل جديد",
    hero_pill: "منصة ذكية · تعلم الآلة ومعالجة اللغة",
    hero_title_1: "ضاغط الهواء ",
    hero_title_accent: "المناسب لاحتياجاتك",
    hero_title_2: "، بتوصية من الذكاء الاصطناعي",
    hero_subtitle: "ضواغط المكبس، اللولبية، الثابتة والمتنقلة وقطع الغيار للورشات، الكراجات، المصانع والأوراش.",
    btn_voir_catalogue: "تصفح الكتالوج",
    btn_obtenir_reco: "احصل على توصية",
    kpi_precision_lbl: "دقة النموذج",
    kpi_latence_lbl: "سرعة الاستجابة",
    kpi_lang_lbl: "واجهة ثنائية اللغة",
    feat_cat_title: "كتالوج تفاعلي",
    feat_cat_desc: "24 ضاغطاً صناعياً وقطع غيار مع بطاقات تقنية مفصلة.",
    feat_ml_title: "توصية بالذكاء الاصطناعي",
    feat_ml_desc: "نموذج Random Forest مدرب على 1800 ملف عميل بالمغرب.",
    feat_nlp_title: "مساعد محادثة ذكي",
    feat_nlp_desc: "تحليل NLP يتعامل مع الأخطاء الإملائية وينشئ عروض الأسعار.",
    feat_pdf_title: "عرض سعر PDF تلقائي",
    feat_pdf_desc: "حساب الضريبة 20% وتوليد PDF احترافي عبر ReportLab برقم ICE.",
    cat_title: "الكتالوج",
    cat_filters: "تصفية النتائج",
    cat_type: "النوع",
    cat_budget: "الميزانية القصوى (درهم)",
    cat_power: "القدرة الكهربائية",
    cat_apply: "تطبيق",
    cat_search_ph: "ابحث عن منتج...",
    btn_demander_devis: "طلب عرض سعر",
    btn_details: "التفاصيل",
    rec_profile_title: "ملف احتياجك",
    rec_submit: "الحصول على التوصية",
    rec_best_badge: "أفضل توصية",
    rec_conf_label: "نسبة الثقة (Random Forest)",
    rec_alt_title: "البدائل المقترحة",
    rec_gen_pdf: "توليد عرض السعر PDF",
    chat_title: "مساعد AirPro",
    chat_online: "متصل",
    chat_send: "إرسال",
    chat_ph: "اكتب رسالتك هنا...",
    nlp_title: "مراحل معالجة اللغة (NLP)",
    devis_builder_title: "إعداد عرض السعر",
    devis_generate_btn: "حفظ وتحميل PDF",
    devis_history_title: "عروض الأسعار الأخيرة",
    dash_title: "لوحة تحليلات البيانات",
    dash_demandes: "الطلبات المستلمة",
    dash_devis: "عروض الأسعار",
    dash_precision: "دقة نموذج التوصية",
    dash_latence: "متوسط وقت الاستجابة",
    dash_by_day: "الطلبات حسب اليوم",
    dash_by_type: "التوزيع حسب النوع",
    dash_top_prod: "المنتجات الأكثر طلباً",
    dash_matplotlib: "رسم بياني مولد عبر الخادم (Matplotlib + Pandas)",
    fab_chat: "مساعد AirPro",
  }
};

function getCurrentLang() {
  return localStorage.getItem("airpro_lang") || "fr";
}

function setLanguage(lang) {
  localStorage.setItem("airpro_lang", lang);
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";

  document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.lang === lang);
  });

  const dict = TRANSLATIONS[lang] || TRANSLATIONS.fr;
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.dataset.i18n;
    if (dict[key]) {
      el.textContent = dict[key];
    }
  });
  document.querySelectorAll("[data-i18n-ph]").forEach((el) => {
    const key = el.dataset.i18nPh;
    if (dict[key]) {
      el.placeholder = dict[key];
    }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  setLanguage(getCurrentLang());
  document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.addEventListener("click", () => setLanguage(btn.dataset.lang));
  });
});
