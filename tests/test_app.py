"""Tests automatisés : pages HTML, Auth, RBAC (Client vs Admin Amine), ML, NLP, PDF, Matplotlib."""

from __future__ import annotations

import uuid
import unittest

from app import create_app


class AirProTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()

    def setUp(self):
        self.client = self.app.test_client()

    def test_public_pages_and_protected_redirects(self):
        for route in ["/", "/catalogue", "/recommandation", "/assistant", "/connexion", "/inscription"]:
            resp = self.client.get(route)
            self.assertEqual(resp.status_code, 200, f"Public route failed: {route}")

        # Visiteur anonyme bloqué sur Dashboard et Devis
        for protected in ["/dashboard", "/devis"]:
            resp = self.client.get(protected)
            self.assertEqual(resp.status_code, 302)
            self.assertIn("/connexion", resp.headers["Location"])

        self.assertEqual(self.client.get("/api/dashboard").status_code, 401)
        self.assertEqual(self.client.get("/api/devis").status_code, 401)
        self.assertEqual(self.client.get("/api/devis/DEV0001/pdf").status_code, 401)

    def test_catalogue_and_recommender(self):
        resp = self.client.get("/api/compresseurs")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(len(data["compresseurs"]), 24)

        rec = self.client.post(
            "/api/recommander",
            json={
                "secteur_activite": "Atelier mécanique",
                "utilisation_souhaitee": "Outils pneumatiques",
                "environnement_utilisation": "Environnement poussiéreux",
                "type_prefere": "À piston",
                "heures_utilisation_par_jour": 6,
                "puissance_min_souhaitee_kw": 3,
                "pression_souhaitee_bar": 10,
                "debit_min_souhaite_m3_min": 0.6,
                "budget_max_mad": 20000,
                "save_profile": False,
            },
        )
        self.assertEqual(rec.status_code, 200)
        rec_data = rec.get_json()
        self.assertLess(rec_data["latency_ms"], 1000)
        self.assertGreaterEqual(rec_data["model_metrics"]["type_test_accuracy"], 90.0)

    def test_chatbot_typos_fallback_and_auth_gate(self):
        r1 = self.client.post(
            "/api/chat",
            json={"message": "Bonjour, c quoi la difrence entre compreseur a piston et a vis ?"},
        )
        d1 = r1.get_json()
        self.assertEqual(d1["intent"], "comparaison_types")
        self.assertFalse(d1["is_fallback"])

        r2 = self.client.post(
            "/api/chat",
            json={"message": "recette couscous marocain aujourd hui"},
        )
        self.assertTrue(r2.get_json()["is_fallback"])

        # Anonyme qui demande un devis via chatbot -> invitation à se connecter
        r3 = self.client.post("/api/chat", json={"message": "oui, genere moi un devis"})
        self.assertTrue(r3.get_json().get("auth_required"))

    def test_client_registration_own_devis_only_and_no_dashboard(self):
        email = f"client_{uuid.uuid4().hex[:8]}@test.ma"
        reg = self.client.post(
            "/api/auth/register",
            json={
                "nom_complet": "Atelier Test RBAC",
                "email": email,
                "password": "Password123",
                "ville": "Rabat",
                "type_client": "Entreprise",
                "ice": "001122334455667",
            },
        )
        self.assertEqual(reg.status_code, 201)

        # Client ne peut PAS voir le dashboard ni les stats admin
        self.assertEqual(self.client.get("/dashboard").status_code, 403)
        self.assertEqual(self.client.get("/api/dashboard").status_code, 403)
        self.assertEqual(self.client.get("/api/charts/overview.png").status_code, 403)

        # Client peut demander son propre devis et télécharger SON PDF
        devis_resp = self.client.post(
            "/api/devis",
            json={
                "id_compresseur": "CMP010",
                "quantite": 1,
                "options": [{"designation": "Kit filtre + huile", "quantite": 1, "prix_unitaire_mad": 390}],
            },
        )
        self.assertEqual(devis_resp.status_code, 201)
        created = devis_resp.get_json()

        own_pdf = self.client.get(created["pdf_url"])
        self.assertEqual(own_pdf.status_code, 200)
        self.assertTrue(own_pdf.data.startswith(b"%PDF"))

        # Client ne voit que ses propres devis
        list_resp = self.client.get("/api/devis")
        self.assertEqual(list_resp.status_code, 200)
        list_data = list_resp.get_json()
        self.assertEqual(list_data["scope"], "mine")
        self.assertEqual(len(list_data["devis"]), 1)

        # Client ne peut PAS télécharger le devis d'un autre client (DEV0001)
        other_pdf = self.client.get("/api/devis/DEV0001/pdf")
        self.assertEqual(other_pdf.status_code, 403)

    def test_admin_amine_full_access(self):
        login = self.client.post(
            "/api/auth/login",
            json={"email": "Amine", "password": "Amine@2026"},
        )
        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.get_json()["user"]["role"], "admin")

        # Amine voit le dashboard, le graphique Matplotlib et la liste des utilisateurs
        self.assertEqual(self.client.get("/dashboard").status_code, 200)
        dash = self.client.get("/api/dashboard")
        self.assertEqual(dash.status_code, 200)
        dash_data = dash.get_json()
        self.assertGreaterEqual(dash_data["kpis"]["demandes_recues"], 1800)
        self.assertGreaterEqual(len(dash_data["utilisateurs"]), 2)

        img = self.client.get("/api/charts/overview.png")
        self.assertEqual(img.status_code, 200)
        self.assertTrue(img.data.startswith(b"\x89PNG"))

        # Amine voit tous les devis et peut télécharger n'importe quel devis PDF
        all_devis = self.client.get("/api/devis?limit=5")
        self.assertEqual(all_devis.status_code, 200)
        self.assertEqual(all_devis.get_json()["scope"], "all")

        any_pdf = self.client.get("/api/devis/DEV0001/pdf")
        self.assertEqual(any_pdf.status_code, 200)
        self.assertTrue(any_pdf.data.startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
