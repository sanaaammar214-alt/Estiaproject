"""Providers Email : SMTP (stdlib), Resend (API), Odoo Mail (JSON-RPC).

Sélection par ``NOTIFY_EMAIL_PROVIDER`` parmi ``smtp`` (défaut), ``resend``,
``odoo``, ``disabled``.

Aucune dépendance pip : on utilise ``smtplib`` / ``email.message`` de la
stdlib pour SMTP, ``urllib`` pour Resend (via ``utils.post_json``), et le
client Odoo existant du projet pour le module Mail d'Odoo.
"""
from __future__ import annotations

import logging
import os
import smtplib
import ssl
from email.message import EmailMessage
from typing import Optional

from backend.notifications.base import (
    NotificationMessage,
    NotificationProvider,
    NotificationResult,
)
from backend.notifications.utils import is_valid_email, post_json

logger = logging.getLogger("stationa.notifications")


def _check_email_basics(provider: NotificationProvider, message: NotificationMessage) -> Optional[NotificationResult]:
    """Vérifie le destinataire et la présence d'un contenu."""
    if not is_valid_email(message.to):
        return provider._skipped(f"adresse email invalide : {message.to!r}")
    if not (message.text or "").strip():
        return provider._skipped("corps email vide")
    return None


# =============================================================================
# SMTP (stdlib)
# =============================================================================


class SmtpProvider(NotificationProvider):
    """Provider SMTP basé sur ``smtplib`` (stdlib).

    Variables d'environnement :
        SMTP_HOST          : hôte SMTP (ex. ``smtp.gmail.com``).
        SMTP_PORT          : port (587 STARTTLS par défaut, 465 SSL accepté).
        SMTP_USERNAME      : login.
        SMTP_PASSWORD      : mot de passe / app password.
        SMTP_FROM          : adresse expéditrice (défaut = SMTP_USERNAME).
        SMTP_USE_SSL       : "true" pour SMTPS implicite (port 465 typique).
    """

    name = "smtp"
    channel = "email"

    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        sender: Optional[str] = None,
        use_ssl: Optional[bool] = None,
        timeout: int = 10,
    ) -> None:
        self.host = host or os.getenv("SMTP_HOST") or ""
        try:
            self.port = int(port or os.getenv("SMTP_PORT") or 587)
        except (TypeError, ValueError):
            self.port = 587
        self.username = username or os.getenv("SMTP_USERNAME") or ""
        self.password = password or os.getenv("SMTP_PASSWORD") or ""
        self.sender = sender or os.getenv("SMTP_FROM") or self.username
        if use_ssl is None:
            self.use_ssl = (os.getenv("SMTP_USE_SSL") or "").lower() in {"1", "true", "yes"}
        else:
            self.use_ssl = bool(use_ssl)
        self.timeout = timeout

    def is_enabled(self) -> bool:
        # On exige host + sender ; les credentials peuvent être vides pour un
        # relais SMTP local sans authentification.
        return bool(self.host and self.sender)

    def send(self, message: NotificationMessage) -> NotificationResult:
        if not self.is_enabled():
            return self._disabled("SMTP_HOST ou SMTP_FROM absent")

        rejected = _check_email_basics(self, message)
        if rejected:
            return rejected

        msg = EmailMessage()
        msg["From"] = self.sender
        msg["To"] = message.to
        msg["Subject"] = message.subject or "Station A"
        msg.set_content(message.text or "")

        try:
            if self.use_ssl:
                context = ssl.create_default_context()
                with smtplib.SMTP_SSL(self.host, self.port, timeout=self.timeout, context=context) as server:
                    if self.username:
                        server.login(self.username, self.password)
                    server.send_message(msg)
            else:
                with smtplib.SMTP(self.host, self.port, timeout=self.timeout) as server:
                    server.ehlo()
                    try:
                        server.starttls(context=ssl.create_default_context())
                        server.ehlo()
                    except smtplib.SMTPException:
                        # Pas de STARTTLS dispo (relais local) — on continue en clair.
                        logger.info("[email/smtp] STARTTLS indisponible, envoi non chiffré.")
                    if self.username:
                        server.login(self.username, self.password)
                    server.send_message(msg)
        except (smtplib.SMTPException, ssl.SSLError, OSError, TimeoutError) as exc:
            logger.warning("[email/smtp] erreur d'envoi : %s", exc)
            return self._failed(f"smtp : {exc}")

        return self._sent(detail=f"smtp {self.host}:{self.port}")


# =============================================================================
# Resend (API)
# =============================================================================


class ResendProvider(NotificationProvider):
    """Provider Resend (https://resend.com). API REST très simple.

    Variables d'environnement :
        RESEND_API_KEY : clé API Resend.
        RESEND_FROM    : expéditeur (ex. ``ESTIA <estia@stationa.ma>``).
    """

    name = "resend"
    channel = "email"

    def __init__(self, api_key: Optional[str] = None, sender: Optional[str] = None) -> None:
        self.api_key = api_key or os.getenv("RESEND_API_KEY") or ""
        self.sender = sender or os.getenv("RESEND_FROM") or ""

    def is_enabled(self) -> bool:
        return bool(self.api_key and self.sender)

    def send(self, message: NotificationMessage) -> NotificationResult:
        if not self.is_enabled():
            return self._disabled("RESEND_API_KEY ou RESEND_FROM absent")

        rejected = _check_email_basics(self, message)
        if rejected:
            return rejected

        payload = {
            "from": self.sender,
            "to": [message.to],
            "subject": message.subject or "Station A",
            "text": message.text or "",
        }
        try:
            status_code, body = post_json(
                "https://api.resend.com/emails",
                payload,
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
        except Exception as exc:
            logger.warning("[email/resend] erreur réseau : %s", exc)
            return self._failed(f"erreur réseau : {exc}")

        if 200 <= status_code < 300:
            return self._sent(external_id=body.get("id"))

        detail = body.get("message") or body.get("error") or f"HTTP {status_code}"
        logger.warning("[email/resend] échec : %s", detail)
        return self._failed(str(detail))


# =============================================================================
# Odoo Mail (réutilise le client JSON-RPC existant)
# =============================================================================


class OdooMailProvider(NotificationProvider):
    """Provider qui pousse l'email via le module ``mail`` d'Odoo.

    Stratégie : on crée un enregistrement ``mail.mail`` puis on appelle
    ``send`` dessus. Cela permet de bénéficier de la configuration outgoing
    server d'Odoo et de tracer l'email dans la timeline du lead.

    Pas de variable dédiée : on s'appuie sur la configuration Odoo existante
    (``ODOO_URL``, ``ODOO_DB``, ``ODOO_USERNAME``, ``ODOO_PASSWORD``).
    """

    name = "odoo"
    channel = "email"

    def is_enabled(self) -> bool:
        # On considère le provider actif si la configuration Odoo de base est présente.
        return bool(os.getenv("ODOO_URL") and os.getenv("ODOO_DB"))

    def send(self, message: NotificationMessage) -> NotificationResult:
        if not self.is_enabled():
            return self._disabled("configuration Odoo absente")

        rejected = _check_email_basics(self, message)
        if rejected:
            return rejected

        try:
            from backend.odoo.client import OdooError, get_client
        except Exception as exc:  # pragma: no cover - sécurité d'import
            return self._failed(f"client Odoo introuvable : {exc}")

        try:
            client = get_client()
            mail_id = int(
                client.call(
                    "mail.mail",
                    "create",
                    [
                        {
                            "subject": message.subject or "Station A",
                            "body_html": (message.text or "").replace("\n", "<br/>"),
                            "email_to": message.to,
                            "auto_delete": False,
                        }
                    ],
                )
            )
            client.call("mail.mail", "send", [[mail_id]])
            return self._sent(external_id=str(mail_id), detail="odoo mail.mail")
        except OdooError as exc:
            logger.warning("[email/odoo] erreur Odoo : %s", exc)
            return self._failed(f"odoo : {exc}")
        except Exception as exc:  # filet de sécurité — jamais d'exception qui remonte
            logger.warning("[email/odoo] erreur inattendue : %s", exc)
            return self._failed(f"odoo : {exc}")


# =============================================================================
# Provider désactivé
# =============================================================================


class DisabledEmailProvider(NotificationProvider):
    """Provider neutre : renvoie toujours ``status=disabled``."""

    name = "disabled"
    channel = "email"

    def is_enabled(self) -> bool:
        return False

    def send(self, message: NotificationMessage) -> NotificationResult:
        return self._disabled("Email désactivé (NOTIFY_EMAIL_PROVIDER=disabled)")


# =============================================================================
# Factory
# =============================================================================


def get_email_provider() -> NotificationProvider:
    """Construit le provider Email selon ``NOTIFY_EMAIL_PROVIDER``."""
    choice = (os.getenv("NOTIFY_EMAIL_PROVIDER") or "smtp").strip().lower()
    if choice == "smtp":
        return SmtpProvider()
    if choice == "resend":
        return ResendProvider()
    if choice == "odoo":
        return OdooMailProvider()
    if choice in {"disabled", "none", "off"}:
        return DisabledEmailProvider()

    logger.warning("[email] NOTIFY_EMAIL_PROVIDER=%r inconnu -> disabled", choice)
    return DisabledEmailProvider()
