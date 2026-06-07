"""Providers WhatsApp : Meta Cloud API (officiel) et Twilio.

Deux providers interchangeables, sélectionnés par ``NOTIFY_WHATSAPP_PROVIDER`` :
``meta`` (défaut), ``twilio``, ou ``disabled``.

Règles Meta strictement appliquées AVANT toute requête réseau :

1. ``opted_in`` obligatoire — pas d'envoi sans consentement explicite
   du destinataire (sinon ``status=skipped``, jamais ``failed``).
2. Hors fenêtre 24h (``in_24h_window=False``) : seuls les templates
   pré-approuvés sont autorisés. Si ``template_name`` est vide, on
   refuse en ``skipped``.
3. Dans la fenêtre 24h : on peut envoyer du texte libre.

Aucune dépendance pip : on utilise ``urllib`` (cf. ``utils.post_json``)
exactement comme le client Odoo du projet — module 100 % import-safe.
"""
from __future__ import annotations

import logging
import os
from typing import Optional

from backend.notifications.base import (
    NotificationMessage,
    NotificationProvider,
    NotificationResult,
    Status,
)
from backend.notifications.utils import normalize_moroccan_phone, post_json

logger = logging.getLogger("stationa.notifications")

# Version de l'API Meta Graph — pinnée pour stabiliser le contrat.
_META_GRAPH_VERSION = "v20.0"
_TWILIO_API_BASE = "https://api.twilio.com/2010-04-01"


def _check_whatsapp_policy(provider: NotificationProvider, message: NotificationMessage) -> Optional[NotificationResult]:
    """Vérifie les règles métier WhatsApp avant l'envoi.

    Retourne un ``NotificationResult`` de refus (``skipped``) si une règle est
    violée, ou ``None`` si tout est OK.
    """
    if not message.opted_in:
        return provider._skipped("opt-in WhatsApp manquant — règle Meta")

    if not message.in_24h_window and not message.template_name:
        return provider._skipped("hors fenêtre 24h sans template pré-approuvé")

    if not normalize_moroccan_phone(message.to):
        return provider._skipped(f"numéro destinataire invalide : {message.to!r}")

    if message.in_24h_window and not (message.text or "").strip() and not message.template_name:
        return provider._skipped("aucun contenu (ni text ni template)")

    return None


# =============================================================================
# Meta Cloud API
# =============================================================================


class MetaCloudProvider(NotificationProvider):
    """Provider officiel WhatsApp Cloud API (Meta).

    Variables d'environnement :
        WHATSAPP_TOKEN     : access token (Meta Business System User).
        WHATSAPP_PHONE_ID  : Phone Number ID Meta.
        WHATSAPP_TEMPLATE_LANG (optionnel) : code langue par défaut des
            templates Meta — défaut ``fr`` (les templates AR/darija ont
            leur propre code, défini dans le Business Manager).
    """

    name = "meta"
    channel = "whatsapp"

    def __init__(
        self,
        token: Optional[str] = None,
        phone_id: Optional[str] = None,
        template_lang: Optional[str] = None,
    ) -> None:
        self.token = token or os.getenv("WHATSAPP_TOKEN") or ""
        self.phone_id = phone_id or os.getenv("WHATSAPP_PHONE_ID") or ""
        self.template_lang = template_lang or os.getenv("WHATSAPP_TEMPLATE_LANG") or "fr"

    def is_enabled(self) -> bool:
        return bool(self.token and self.phone_id)

    def send(self, message: NotificationMessage) -> NotificationResult:
        if not self.is_enabled():
            return self._disabled("WHATSAPP_TOKEN ou WHATSAPP_PHONE_ID absent")

        # 1. Politique Meta (opt-in, fenêtre 24h, numéro).
        rejected = _check_whatsapp_policy(self, message)
        if rejected:
            return rejected

        to = normalize_moroccan_phone(message.to) or message.to
        url = f"https://graph.facebook.com/{_META_GRAPH_VERSION}/{self.phone_id}/messages"
        headers = {"Authorization": f"Bearer {self.token}"}

        # 2. Construction du payload selon le mode (template vs texte libre).
        if not message.in_24h_window or message.template_name:
            # Mode template (obligatoire hors fenêtre 24h).
            lang_code = self._meta_lang_code(message.language)
            components = []
            if message.template_params:
                components.append(
                    {
                        "type": "body",
                        "parameters": [
                            {"type": "text", "text": p} for p in message.template_params
                        ],
                    }
                )
            payload = {
                "messaging_product": "whatsapp",
                "to": to,
                "type": "template",
                "template": {
                    "name": message.template_name,
                    "language": {"code": lang_code},
                    "components": components,
                },
            }
        else:
            # Mode texte libre (autorisé seulement dans la fenêtre 24h).
            payload = {
                "messaging_product": "whatsapp",
                "to": to,
                "type": "text",
                "text": {"body": message.text or ""},
            }

        # 3. Appel réseau avec capture exhaustive.
        try:
            status_code, body = post_json(url, payload, headers=headers)
        except Exception as exc:  # urllib peut lever URLError/timeout/ssl/etc.
            logger.warning("[whatsapp/meta] erreur réseau : %s", exc)
            return self._failed(f"erreur réseau : {exc}")

        if 200 <= status_code < 300:
            external_id = self._extract_meta_id(body)
            return self._sent(external_id=external_id)

        # 4. Erreur côté Meta : on remonte le message diagnostique.
        detail = self._meta_error_detail(body) or f"HTTP {status_code}"
        logger.warning("[whatsapp/meta] échec envoi : %s", detail)
        return self._failed(detail)

    @staticmethod
    def _meta_lang_code(language: Optional[str]) -> str:
        """Map langue ESTIA -> code langue Meta (à recouper avec les templates déclarés)."""
        mapping = {"fr": "fr", "ar": "ar", "darija": "ar_MA"}
        return mapping.get((language or "").lower(), "fr")

    @staticmethod
    def _extract_meta_id(body: dict) -> Optional[str]:
        try:
            messages = body.get("messages") or []
            if messages and isinstance(messages, list):
                return messages[0].get("id")
        except Exception:
            pass
        return None

    @staticmethod
    def _meta_error_detail(body: dict) -> str:
        err = body.get("error") if isinstance(body, dict) else None
        if isinstance(err, dict):
            return err.get("message") or err.get("type") or ""
        return ""


# =============================================================================
# Twilio
# =============================================================================


class TwilioProvider(NotificationProvider):
    """Provider WhatsApp via Twilio (utile en démo / fallback).

    Variables d'environnement :
        TWILIO_ACCOUNT_SID  : identifiant du compte Twilio.
        TWILIO_AUTH_TOKEN   : token d'authentification (Basic Auth).
        TWILIO_WHATSAPP_FROM: numéro expéditeur, ex. ``whatsapp:+14155238886``
            (sandbox Twilio).
    """

    name = "twilio"
    channel = "whatsapp"

    def __init__(
        self,
        account_sid: Optional[str] = None,
        auth_token: Optional[str] = None,
        from_number: Optional[str] = None,
    ) -> None:
        self.account_sid = account_sid or os.getenv("TWILIO_ACCOUNT_SID") or ""
        self.auth_token = auth_token or os.getenv("TWILIO_AUTH_TOKEN") or ""
        self.from_number = from_number or os.getenv("TWILIO_WHATSAPP_FROM") or ""

    def is_enabled(self) -> bool:
        return bool(self.account_sid and self.auth_token and self.from_number)

    def send(self, message: NotificationMessage) -> NotificationResult:
        if not self.is_enabled():
            return self._disabled("variables TWILIO_* manquantes")

        # Les règles Meta s'appliquent aussi côté Twilio (Twilio propage les politiques WhatsApp).
        rejected = _check_whatsapp_policy(self, message)
        if rejected:
            return rejected

        to_digits = normalize_moroccan_phone(message.to) or message.to
        # Twilio attend le format "whatsapp:+E164".
        to = f"whatsapp:+{to_digits}"
        from_ = self.from_number if self.from_number.startswith("whatsapp:") else f"whatsapp:{self.from_number}"

        # Si un template est exigé (hors fenêtre 24h), on l'injecte en clair :
        # Twilio interpole ses Content Templates côté plateforme — pour rester
        # générique, on envoie le corps déjà rendu (acceptable pour la démo PFE).
        body_text = (message.text or "").strip()
        if not body_text and message.template_params:
            body_text = " ".join(message.template_params)

        payload = {"To": to, "From": from_, "Body": body_text or message.template_name or ""}
        url = f"{_TWILIO_API_BASE}/Accounts/{self.account_sid}/Messages.json"

        try:
            status_code, body = post_json(
                url, payload, auth=(self.account_sid, self.auth_token), form_encoded=True
            )
        except Exception as exc:
            logger.warning("[whatsapp/twilio] erreur réseau : %s", exc)
            return self._failed(f"erreur réseau : {exc}")

        if 200 <= status_code < 300:
            return self._sent(external_id=body.get("sid"))

        detail = body.get("message") or f"HTTP {status_code}"
        logger.warning("[whatsapp/twilio] échec envoi : %s", detail)
        return self._failed(str(detail))


# =============================================================================
# Provider désactivé (sentinel)
# =============================================================================


class DisabledWhatsAppProvider(NotificationProvider):
    """Provider neutre : renvoie toujours ``status=disabled``."""

    name = "disabled"
    channel = "whatsapp"

    def is_enabled(self) -> bool:
        return False

    def send(self, message: NotificationMessage) -> NotificationResult:
        return self._disabled("WhatsApp désactivé (NOTIFY_WHATSAPP_PROVIDER=disabled)")


# =============================================================================
# Factory
# =============================================================================


def get_whatsapp_provider() -> NotificationProvider:
    """Construit le provider WhatsApp selon ``NOTIFY_WHATSAPP_PROVIDER``.

    Comportement par défaut : si la variable n'est pas définie, on tente
    ``meta``. Si la configuration Meta est absente, le provider renverra
    de toute façon ``status=disabled`` (jamais d'exception).
    """
    choice = (os.getenv("NOTIFY_WHATSAPP_PROVIDER") or "meta").strip().lower()
    if choice == "meta":
        return MetaCloudProvider()
    if choice == "twilio":
        return TwilioProvider()
    if choice in {"disabled", "none", "off"}:
        return DisabledWhatsAppProvider()

    logger.warning("[whatsapp] NOTIFY_WHATSAPP_PROVIDER=%r inconnu -> disabled", choice)
    return DisabledWhatsAppProvider()
