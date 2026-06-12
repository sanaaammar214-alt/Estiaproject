"""Tests du module notifications en mode « désactivé » (sans aucune clé).

Objectif principal (cahier des charges PFE) : prouver la **dégradation
gracieuse**. Aucun provider ne doit lever d'exception quand la configuration
est absente, et le flux métier ``POST /lead`` doit fonctionner même quand les
notifications sont coupées.

Écrit en ``unittest`` (stdlib) pour être exécutable sans dépendance ajoutée :

    python -m unittest tests.test_notifications_disabled -v

Les tests sont également compatibles pytest si présent.
"""
from __future__ import annotations

import os
import unittest

# On force l'absence de toute configuration de notification AVANT les imports
# qui pourraient lire l'environnement, pour garantir un état "disabled" net.
for _var in (
    "NOTIFY_WHATSAPP_PROVIDER", "NOTIFY_EMAIL_PROVIDER",
    "WHATSAPP_TOKEN", "WHATSAPP_PHONE_ID",
    "TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_WHATSAPP_FROM",
    "SMTP_HOST", "SMTP_FROM", "RESEND_API_KEY", "RESEND_FROM",
):
    os.environ.pop(_var, None)

from backend.notifications.base import NotificationMessage, Status
from backend.notifications.email import (
    OdooMailProvider,
    ResendProvider,
    SmtpProvider,
)
from backend.notifications.service import NotificationService
from backend.notifications.utils import normalize_moroccan_phone
from backend.notifications.whatsapp import MetaCloudProvider, TwilioProvider


# Un message « complet » : opt-in + template, pour s'assurer que c'est bien la
# config manquante (et non une règle métier) qui produit le status disabled.
def _wa_message() -> NotificationMessage:
    return NotificationMessage(
        to="0612345678",
        language="fr",
        text="Bonjour",
        template_name="lead_confirmation_fr",
        template_params=["Sanaa", "Lalla Home"],
        opted_in=True,
        in_24h_window=False,
    )


def _email_message() -> NotificationMessage:
    return NotificationMessage(
        to="porteur@example.com", language="fr", subject="Test", text="Bonjour"
    )


class TestProvidersDisabled(unittest.TestCase):
    """Chaque provider, sans clé, renvoie status=disabled sans lever."""

    def test_meta_whatsapp_disabled(self) -> None:
        res = MetaCloudProvider(token="", phone_id="").send(_wa_message())
        self.assertEqual(res.status, Status.DISABLED)
        self.assertEqual(res.channel, "whatsapp")

    def test_twilio_whatsapp_disabled(self) -> None:
        res = TwilioProvider(account_sid="", auth_token="", from_number="").send(_wa_message())
        self.assertEqual(res.status, Status.DISABLED)

    def test_smtp_email_disabled(self) -> None:
        res = SmtpProvider(host="", sender="").send(_email_message())
        self.assertEqual(res.status, Status.DISABLED)

    def test_resend_email_disabled(self) -> None:
        res = ResendProvider(api_key="", sender="").send(_email_message())
        self.assertEqual(res.status, Status.DISABLED)

    def test_odoo_email_disabled(self) -> None:
        # Sans ODOO_URL/ODOO_DB, le provider Odoo est désactivé.
        for var in ("ODOO_URL", "ODOO_DB"):
            os.environ.pop(var, None)
        res = OdooMailProvider().send(_email_message())
        self.assertEqual(res.status, Status.DISABLED)


class TestWhatsAppPolicy(unittest.TestCase):
    """Les règles Meta sont appliquées avant tout appel réseau (status=skipped)."""

    def setUp(self) -> None:
        # Provider Meta "configuré" mais on ne fera jamais d'appel réseau :
        # les règles métier doivent court-circuiter avant.
        self.meta = MetaCloudProvider(token="FAKE", phone_id="123")

    def test_no_optin_is_skipped(self) -> None:
        msg = _wa_message()
        msg.opted_in = False
        res = self.meta.send(msg)
        self.assertEqual(res.status, Status.SKIPPED)
        self.assertIn("opt-in", res.detail)

    def test_outside_window_without_template_is_skipped(self) -> None:
        msg = _wa_message()
        msg.opted_in = True
        msg.in_24h_window = False
        msg.template_name = None
        res = self.meta.send(msg)
        self.assertEqual(res.status, Status.SKIPPED)
        self.assertIn("template", res.detail)


class TestPhoneNormalization(unittest.TestCase):
    """Normalisation E.164 des numéros marocains."""

    def test_local_format(self) -> None:
        self.assertEqual(normalize_moroccan_phone("0612345678"), "212612345678")

    def test_international_plus(self) -> None:
        self.assertEqual(normalize_moroccan_phone("+212 612-34-56-78"), "212612345678")

    def test_double_zero_prefix(self) -> None:
        self.assertEqual(normalize_moroccan_phone("00212612345678"), "212612345678")

    def test_missing_leading_zero(self) -> None:
        self.assertEqual(normalize_moroccan_phone("612345678"), "212612345678")

    def test_empty(self) -> None:
        self.assertIsNone(normalize_moroccan_phone(""))


class TestServiceDisabled(unittest.TestCase):
    """La façade renvoie des résultats structurés sans jamais lever."""

    def setUp(self) -> None:
        # Service construit avec les factories par défaut -> providers disabled.
        self.service = NotificationService()

    def test_lead_created_no_exception(self) -> None:
        result = self.service.notify_lead_created(
            {
                "name": "Sanaa",
                "telephone": "0612345678",
                "email": "sanaa@example.com",
                "language": "darija",
            },
            programme="Lalla_Home",
            opted_in_whatsapp=True,
        )
        # Les deux canaux présents, aucun en "sent" (pas de clés), aucun crash.
        self.assertIn("whatsapp", result)
        self.assertIn("email", result)
        self.assertNotEqual(result["whatsapp"]["status"], Status.SENT.value)
        self.assertNotEqual(result["email"]["status"], Status.SENT.value)

    def test_lead_created_without_contact_is_skipped(self) -> None:
        result = self.service.notify_lead_created(
            {"name": "Anonyme", "language": "fr"}, programme="Fikra"
        )
        self.assertEqual(result["whatsapp"]["status"], Status.SKIPPED.value)
        self.assertEqual(result["email"]["status"], Status.SKIPPED.value)

    def test_stage_changed_no_exception(self) -> None:
        result = self.service.notify_stage_changed(
            {"name": "Sanaa", "telephone": "0612345678", "language": "fr"},
            old_stage="Qualifié par ESTIA",
            new_stage="Inscrit au programme",
            programme="Tamwil",
            opted_in_whatsapp=True,
        )
        self.assertIn("whatsapp", result)
        self.assertEqual(result["new_stage"], "Inscrit au programme")

    def test_campaign_counts_are_consistent(self) -> None:
        recipients = [
            {"name": "A", "telephone": "0612345678", "opted_in_whatsapp": True, "language": "fr"},
            {"name": "B", "telephone": "0623456789", "opted_in_whatsapp": False, "language": "ar"},
            {"name": "C", "telephone": "", "language": "fr"},
        ]
        summary = self.service.send_campaign(
            recipients, {"message": "Promo", "objet": "Hello", "cta": "Go"}, channel="whatsapp"
        )
        self.assertEqual(summary["total"], 3)
        total = summary["sent"] + summary["skipped"] + summary["failed"] + summary["disabled"]
        self.assertEqual(total, 3)
        # C (sans téléphone) est rejeté par la façade -> skipped.
        # A et B ont un téléphone valide mais le provider n'est pas configuré
        # (is_enabled() False) : le statut "disabled" prime sur la règle opt-in,
        # car on ne peut pas évaluer la politique d'un canal éteint.
        self.assertGreaterEqual(summary["skipped"], 1)
        self.assertEqual(summary["disabled"], 2)
        self.assertEqual(summary["sent"], 0)


class TestLeadEndpointWithNotificationsOff(unittest.TestCase):
    """Le flux POST /lead fonctionne même notifications coupées (et Odoo absent)."""

    @classmethod
    def setUpClass(cls) -> None:
        # Import tardif : charge l'app FastAPI (et RAG) une seule fois.
        from fastapi.testclient import TestClient

        from api.main import app

        cls.client = TestClient(app)

    def test_lead_created_returns_201(self) -> None:
        response = self.client.post(
            "/lead",
            json={
                "name": "Sanaa Ammar",
                "telephone": "0612345678",
                "email": "sanaa@example.com",
                "ville": "Rabat",
                "message": "Programme souhaité : Lalla Home",
                "opted_in_whatsapp": True,
            },
        )
        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(body["status"], "received")
        # Les notifications sont présentes mais coupées : aucun "sent".
        notifs = body.get("notifications") or {}
        if notifs:
            self.assertNotEqual(notifs.get("whatsapp", {}).get("status"), "sent")
            self.assertNotEqual(notifs.get("email", {}).get("status"), "sent")

    def test_stage_changed_endpoint(self) -> None:
        response = self.client.post(
            "/crm/stage-changed",
            json={
                "name": "Sanaa",
                "telephone": "0612345678",
                "language": "fr",
                "programme": "Tamwil",
                "old_stage": "Qualifié par ESTIA",
                "new_stage": "Converti",
                "opted_in_whatsapp": True,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "processed")


class TestLeadQualifiedTrigger(unittest.TestCase):
    """Tests for the new notify_lead_qualified trigger (3 new tests → total 21)."""

    def test_notify_lead_qualified_disabled(self) -> None:
        """notify_lead_qualified() does not raise with disabled providers.

        Both whatsapp and email statuses must be in {disabled, skipped} —
        never 'sent' when no provider credentials are present.
        """
        # Strip all real credentials so providers stay disabled.
        for _var in (
            "NOTIFY_WHATSAPP_PROVIDER", "NOTIFY_EMAIL_PROVIDER",
            "WHATSAPP_TOKEN", "WHATSAPP_PHONE_ID",
            "TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_WHATSAPP_FROM",
            "SMTP_HOST", "SMTP_FROM", "RESEND_API_KEY",
        ):
            os.environ.pop(_var, None)
        os.environ["CALENDLY_URL"] = "https://calendly.com/stationa"

        svc = NotificationService()
        result = svc.notify_lead_qualified(
            {
                "name": "Amina",
                "telephone": "0612345678",
                "email": "amina@test.ma",
                "language": "fr",
            },
            programme="Lalla_Home",
            opted_in_whatsapp=True,
        )

        self.assertIn("whatsapp", result)
        self.assertIn("email", result)
        self.assertIn(result["whatsapp"]["status"], {"disabled", "skipped"})
        self.assertIn(result["email"]["status"],    {"disabled", "skipped"})

    def test_stage_changed_routes_qualified(self) -> None:
        """new_stage='Qualifié' → trigger='lead_qualified', HTTP 200."""
        from fastapi.testclient import TestClient
        from api.main import app

        client = TestClient(app)
        response = client.post(
            "/crm/stage-changed",
            json={
                "name": "Fatima Zahra",
                "telephone": "0612345678",
                "email": "fz@test.ma",
                "language": "fr",
                "programme": "Lalla_Home",
                "old_stage": "Nouveau lead",
                "new_stage": "Qualifié",
                "opted_in_whatsapp": False,
            },
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body.get("status"),  "processed")
        self.assertEqual(body.get("trigger"), "lead_qualified")

    def test_stage_changed_routes_generic(self) -> None:
        """new_stage='Inscrit' → trigger='stage_changed', HTTP 200."""
        from fastapi.testclient import TestClient
        from api.main import app

        client = TestClient(app)
        response = client.post(
            "/crm/stage-changed",
            json={
                "name": "Youssef",
                "telephone": "0623456789",
                "email": "youssef@test.ma",
                "language": "fr",
                "programme": "CFYE",
                "old_stage": "Qualifié par ESTIA",
                "new_stage": "Inscrit au programme",
                "opted_in_whatsapp": False,
            },
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body.get("status"),  "processed")
        self.assertEqual(body.get("trigger"), "stage_changed")


if __name__ == "__main__":
    unittest.main(verbosity=2)
