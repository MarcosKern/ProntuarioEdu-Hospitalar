from unittest.mock import patch

from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from . import demo, views


class UnitNavigationTests(SimpleTestCase):
    @override_settings(ALLOWED_HOSTS=["testserver"], DEMO=True)
    def test_cme_shows_only_its_modules_without_clinical_data(self):
        with patch("portal.views.api.request") as request:
            response = self.client.get(
                reverse("unit", args=[demo.UNITS[-1]["id"]]),
                {"patient_id": demo.PATIENTS[0]["id"], "module": "sinais-vitais"},
            )

        self.assertEqual(response.status_code, 200)
        request.assert_not_called()
        for label in ("Rastreio de Kits", "Área Suja", "Estoque", "Esterilização"):
            self.assertContains(response, label)
        for label in (
            "Pacientes",
            "Sinais Vitais",
            "Prescrição Médica",
            "Nenhum paciente",
        ):
            self.assertNotContains(response, label)

    @override_settings(ALLOWED_HOSTS=["testserver"], DEMO=False)
    def test_api_cme_only_requests_units(self):
        calls = []

        def fake_request(path, *, query=None, data=None):
            calls.append(path)
            if path == "unidades":
                return {"items": demo.UNITS, "total": len(demo.UNITS)}
            raise AssertionError(f"Unexpected API request for CME: {path}")

        with patch("portal.views.api.request", side_effect=fake_request):
            response = self.client.get(
                reverse("unit", args=[demo.UNITS[-1]["id"]]),
                {"patient_id": demo.PATIENTS[0]["id"], "module": "sinais-vitais"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(calls, ["unidades"])

    @override_settings(ALLOWED_HOSTS=["testserver"], DEMO=False)
    def test_incompatible_cme_vitals_url_returns_without_reading_or_posting(self):
        patient_id = demo.PATIENTS[0]["id"]
        visit_id = demo.VISITS[0]["id"]
        cme_id = demo.UNITS[-1]["id"]
        calls = []

        def fake_request(path, *, query=None, data=None):
            calls.append(path)
            if path == "unidades":
                return {"items": demo.UNITS, "total": len(demo.UNITS)}
            if path == f"pacientes/{patient_id}":
                return demo.PATIENTS[0]
            if path == f"atendimentos/{visit_id}":
                return {
                    "id": visit_id,
                    "paciente_id": patient_id,
                    "unidade_id": cme_id,
                }
            raise AssertionError(
                f"Unexpected API request for incompatible CME visit: {path}"
            )

        with patch("portal.views.api.request", side_effect=fake_request):
            response = self.client.get(
                reverse("vitals", args=[patient_id, visit_id]), follow=True
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.request["PATH_INFO"], reverse("unit", args=[cme_id])
        )
        self.assertNotIn(f"atendimentos/{visit_id}/sinais-vitais", calls)
        self.assertContains(response, "Rastreio de Kits")

    @override_settings(ALLOWED_HOSTS=["testserver"], DEMO=True)
    def test_clinical_unit_directory_does_not_show_modules(self):
        response = self.client.get(reverse("unit", args=[demo.UNITS[0]["id"]]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Emergência - Pacientes")
        self.assertContains(response, "Maria Oliveira")
        self.assertNotContains(response, "MÓDULOS")

    @override_settings(ALLOWED_HOSTS=["testserver"], DEMO=True)
    def test_patient_header_uses_reference_details_and_one_current_unit(self):
        patient = demo.PATIENTS[0]
        response = self.client.get(reverse("patient", args=[patient["id"]]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Maria Oliveira")
        self.assertContains(response, "45 anos Leito EM-01")
        self.assertContains(response, "Sepse grave")
        self.assertEqual(response.content.count(b'aria-current="page"'), 1)
        self.assertNotContains(response, "Atendimentos</h2>")

    def test_module_matrix_by_unit(self):
        shared = [label for label, _ in views.SHARED_MODULES]
        self.assertEqual(
            [item["label"] for item in views.modules("emergencia")], shared
        )
        self.assertEqual(
            [item["label"] for item in views.modules("internacao")], shared
        )
        self.assertEqual([item["label"] for item in views.modules("uti")], shared)
        self.assertEqual(
            [item["label"] for item in views.modules("maternidade")],
            shared + [label for label, _ in views.MATERNITY_MODULES],
        )
        self.assertEqual(
            [item["label"] for item in views.modules("centro-cirurgico")],
            shared + ["Cirurgia Segura"],
        )
        self.assertEqual(
            [item["label"] for item in views.modules("cme")],
            [label for label, _ in views.CME_MODULES],
        )
