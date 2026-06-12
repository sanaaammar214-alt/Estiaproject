"""Tests unitaires ciblés du module notifications (cahier des charges PFE).

Complète ``test_notifications_disabled.py`` (dégradation gracieuse) avec :

* normalisation E.164 — tous les formats marocains ;
* politique WhatsApp ``_check_whatsapp_policy`` (opt-in, fenêtre 24h, template,
  numéro invalide) ;
* rendu des templates (variable manquante -> chaîne vide, jamais d'exception) ;
* providers ``disabled`` (toujours ``disabled``) ;
* mode démo (``NOTIFY_MODE=demo`` -> ``sent`` via provider ``demo``,
  sans appel réseau).

Exécutable sans dépendance ajoutée :

    python -m unittest tests.test_notifications -v
"""
from __future__ import annotations

import os
import unittest

# État neutre : on retire toute config réelle ET le mode démo avant les imports,
# pour que chaque test pilote explicitement l'environnement dont il a besoin.
for _var in (
    "NOTIFY_MODE",
    "NOTIFY_WHATSAPP_PROVIDER", "NOTIFY_EMAIL_PROVIDER",
    "WHATSAPP_TOKEN", "WHATSAPP_PHONE_ID",
    "TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_WHATSAPP_FROM",
    "SMTP_HOST", "SMTP_FROM", "RESEND_API_KEY", "RESEND_FROM",
):
    os.environ.pop(_var, None)

from backend.notifications import templates
from backend.notifications.base import NotificationMessage, Status
from backend.notifications.service import NotificationService, demo_mode_enabled
from backend.notifications.utils import normalize_moroccan_phone
from backend.notifications.whatsapp import (
    DisabledWhatsAppProvider,
    MetaCloudProvider,
    _check_whatsapp_policy,
)
from backend.notifications.email import DisabledEmailProvider


class TestPhoneNormalization(unittest.TestCase):
    """Couverture exhaustive des formats marocains -> E.164 (sans +)."""

    def test_local_10_digits(self) -> None:
        self.assertEqual(normalize_moroccan_phone("0612345678"), "212612345678")

    def test_international_plus_with_spaces(self) -> None:
        self.assertEqual(normalize_moroccan_phone("+212 612-34-56-78"), "212612345678")

    def test_double_zero_prefix(self) -> None:
        self.assertEqual(normalize_moroccan_phone("00212612345678"), "212612345678")

    def test_nine_digits_without_leading_zero(self) -> None:
        self.assertEqual(normalize_moroccan_phone("612345678"), "212612345678")

    def test_already_e164(self) -> None:
        self.assertEqual(normalize_moroccan_phone("212612345678"), "212612345678")

    def test_landline_05(self) -> None:
        # Fixe Rabat 05.37... reste un numéro marocain valide.
        self.assertEqual(normalize_moroccan_phone("0537123456"), "212537123456")

    def test_foreign_number_left_as_is(self) -> None:
        # Numéro français déjà en E.164 : toléré tel quel.
        self.assertEqual(normalize_moroccan_phone("33612345678"), "33612345678")

    def test_empty_and_none(self) -> None:
        self.assertIsNone(normalize_moroccan_phone(""))
        self.assertIsNone(normalize_moroccan_phone(None))

    def test_garbage_returns_none(self) -> None:
        self.assertIsNone(normalize_moroccan_phone("abc"))


class TestWhatsAppPolicy(unittest.TestCase):
    """``_check_whatsapp_policy`` : renvoie un refus (skipped) ou None si OK."""

    def setUp(self) -> None:
        self.provider = MetaCloudProvider(token="FAKE", phone_id="123")

    def _msg(self, **over) -> NotificationMessage:
        base = dict(
            to="0612345678", language="fr", text="Bonjour",
            template_name="lead_confirmation_fr", template_params=["Sanaa", "Lalla Home"],
            opted_in=True, in_24h_window=False,
        )
        base.update(over)
        return NotificationMessage(**base)

    def test_ok_returns_none(self) -> None:
        self.assertIsNone(_check_whatsapp_policy(self.provider, self._msg()))

    def test_missing_optin_skipped(self) -> None:
        res = _check_whatsapp_policy(self.provider, self._msg(opted_in=False))
        self.assertIsNotNone(res)
        self.assertEqual(res.status, Status.SKIPPED)
        self.assertIn("opt-in", res.detail)

    def test_outside_window_without_template_skipped(self) -> None:
        res = _check_whatsapp_policy(
            self.provider, self._msg(in_24h_window=False, template_name=None)
        )
        self.assertEqual(res.status, Status.SKIPPED)
        self.assertIn("template", res.detail)

    def test_invalid_phone_skipped(self) -> None:
        res = _check_whatsapp_policy(self.provider, self._msg(to="abc"))
        self.assertEqual(res.status, Status.SKIPPED)
        self.assertIn("invalide", res.detail)

    def test_in_window_free_text_allowed(self) -> None:
        # Dans la fenêtre 24h, texte libre sans template : autorisé.
        self.assertIsNone(
            _check_whatsapp_policy(
                self.provider, self._msg(in_24h_window=True, template_name=None)
            )
        )

    def test_in_window_without_content_skipped(self) -> None:
        res = _check_whatsapp_policy(
            self.provider, self._msg(in_24h_window=True, template_name=None, text="")
        )
        self.assertEqual(res.status, Status.SKIPPED)


class TestTemplateRendering(unittest.TestCase):
    """Rendu localisé : variables manquantes -> chaîne vide, jamais d'exception."""

    def test_lead_created_fills_placeholders(self) -> None:
        subject, text, name, params = templates.render_lead_created(
            "fr", {"name": "Sanaa", "programme": "Lalla Home"}
        )
        self.assertIn("Sanaa", text)
        self.assertIn("Lalla Home", text)
        self.assertEqual(name, "lead_confirmation_fr")
        self.assertEqual(params, ["Sanaa", "Lalla Home"])

    def test_missing_variable_becomes_empty(self) -> None:
        # 'programme' absent -> remplacé par "" (pas de KeyError, pas de '{programme}').
        subject, text, _, params = templates.render_lead_created("fr", {"name": "Sanaa"})
        self.assertNotIn("{programme}", text)
        self.assertNotIn("{name}", text)
        self.assertEqual(params, ["Sanaa", ""])

    def test_unknown_language_falls_back_to_fr(self) -> None:
        _, text_fr, name_fr, _ = templates.render_lead_created("fr", {"name": "X", "programme": "Y"})
        _, text_xx, name_xx, _ = templates.render_lead_created("klingon", {"name": "X", "programme": "Y"})
        self.assertEqual(name_xx, name_fr)
        self.assertEqual(text_xx, text_fr)

    def test_stage_changed_three_params(self) -> None:
        _, _, name, params = templates.render_stage_changed(
            "ar", {"name": "Amina", "programme": "Tamwil", "new_stage": "Converti"}
        )
        self.assertEqual(name, "stage_changed_ar")
        self.assertEqual(params, ["Amina", "Tamwil", "Converti"])


class TestDisabledProviders(unittest.TestCase):
    """Les providers ``disabled`` renvoient toujours ``disabled``, jamais ``sent``."""

    def test_whatsapp_disabled(self) -> None:
        msg = NotificationMessage(to="0612345678", opted_in=True, in_24h_window=True, text="hi")
        res = DisabledWhatsAppProvider().send(msg)
        self.assertEqual(res.status, Status.DISABLED)
        self.assertEqual(res.channel, "whatsapp")

    def test_email_disabled(self) -> None:
        msg = NotificationMessage(to="a@b.com", subject="x", text="hi")
        res = DisabledEmailProvider().send(msg)
        self.assertEqual(res.status, Status.DISABLED)
        self.assertEqual(res.channel, "email")


class TestDemoMode(unittest.TestCase):
    """``NOTIFY_MODE=demo`` -> statut ``sent`` simulé, provider ``demo``."""

    def setUp(self) -> None:
        os.environ["NOTIFY_MODE"] = "demo"

    def tearDown(self) -> None:
        os.environ.pop("NOTIFY_MODE", None)

    def test_flag_detected(self) -> None:
        self.assertTrue(demo_mode_enabled())

    def test_lead_created_simulated_sent(self) -> None:
        svc = NotificationService()
        result = svc.notify_lead_created(
            {"name": "Sanaa", "telephone": "0612345678", "email": "s@x.ma", "language": "fr"},
            programme="Lalla_Home",
            opted_in_whatsapp=True,
        )
        self.assertEqual(result["whatsapp"]["status"], "sent")
        self.assertEqual(result["whatsapp"]["provider"], "demo")
        self.assertEqual(result["email"]["status"], "sent")
        self.assertEqual(result["email"]["provider"], "demo")

    def test_missing_contact_still_skipped_in_demo(self) -> None:
        # Sans téléphone ni email, la façade court-circuite AVANT l'envoi -> skipped.
        svc = NotificationService()
        result = svc.notify_lead_created({"name": "Anonyme", "language": "fr"}, programme="Fikra")
        self.assertEqual(result["whatsapp"]["status"], "skipped")
        self.assertEqual(result["email"]["status"], "skipped")


if __name__ == "__main__":
    unittest.main(verbosity=2)
