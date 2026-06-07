"""Façade ``NotificationService`` : orchestre WhatsApp + Email.

C'est le SEUL point d'entrée utilisé par l'API. Il :

* choisit les providers concrets via les factories (env-driven) ;
* rend les textes localisés (FR/AR/Darija) depuis ``templates.py`` ;
* applique les déclencheurs métier : ``notify_lead_created``,
  ``notify_stage_changed``, ``send_campaign`` ;
* garantit la **dégradation gracieuse** : aucune méthode ne lève jamais
  d'exception ; toute erreur est capturée et reflétée dans les
  ``NotificationResult`` renvoyés.

Choix de conception (soutenance) :
    La façade ne connaît que l'interface ``NotificationProvider``. On peut
    donc remplacer Meta par Twilio, ou SMTP par Resend, sans toucher à cette
    couche — c'est le cœur du pattern Strategy/Adapter.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from backend.notifications import templates
from backend.notifications.base import (
    NotificationMessage,
    NotificationProvider,
    NotificationResult,
    Status,
)
from backend.notifications.email import get_email_provider
from backend.notifications.utils import normalize_moroccan_phone
from backend.notifications.whatsapp import get_whatsapp_provider

logger = logging.getLogger("stationa.notifications")


def _label(programme: Optional[str]) -> str:
    """Libellé lisible d'un programme (underscores -> espaces)."""
    return (programme or "Station A").replace("_", " ")


class NotificationService:
    """Orchestrateur des notifications ESTIA.

    Les providers sont injectables (utile pour les tests) ; à défaut, ils
    sont résolus paresseusement via les factories au premier appel.
    """

    def __init__(
        self,
        whatsapp: Optional[NotificationProvider] = None,
        email: Optional[NotificationProvider] = None,
    ) -> None:
        self._whatsapp = whatsapp
        self._email = email

    # -- Résolution paresseuse des providers ------------------------------
    @property
    def whatsapp(self) -> NotificationProvider:
        if self._whatsapp is None:
            self._whatsapp = get_whatsapp_provider()
        return self._whatsapp

    @property
    def email(self) -> NotificationProvider:
        if self._email is None:
            self._email = get_email_provider()
        return self._email

    # -- Envoi unitaire, toujours sûr -------------------------------------
    def _safe_send(self, provider: NotificationProvider, message: NotificationMessage) -> NotificationResult:
        """Appelle ``provider.send`` en interceptant toute exception résiduelle.

        Les providers ne DOIVENT pas lever, mais ce filet garantit la règle
        d'or même en cas de bug dans un provider.
        """
        try:
            return provider.send(message)
        except Exception as exc:  # pragma: no cover - double filet de sécurité
            logger.warning("[notifications] exception inattendue (%s) : %s", provider.name, exc)
            return NotificationResult(
                channel=provider.channel,
                provider=provider.name,
                status=Status.FAILED,
                detail=f"exception : {exc}",
            )

    # =====================================================================
    # Déclencheur 1 : confirmation à la création du lead
    # =====================================================================
    def notify_lead_created(
        self,
        lead: Dict[str, Any],
        programme: Optional[str] = None,
        *,
        opted_in_whatsapp: bool = False,
        in_24h_window: bool = False,
    ) -> Dict[str, Any]:
        """Envoie une confirmation WhatsApp (template) + Email au porteur.

        Args:
            lead: dict du lead (``name``, ``telephone``, ``email``, ``language``…).
            programme: token de programme (ex. ``Lalla_Home``).
            opted_in_whatsapp: True si le porteur a coché l'opt-in WhatsApp.
            in_24h_window: rarement vrai à la création (le porteur vient
                souvent d'écrire au chatbot, pas au numéro WhatsApp business).

        Returns:
            dict {whatsapp: {...}, email: {...}} — résultats sérialisés.
            Ne lève jamais.
        """
        name = (lead.get("name") or "").strip() or "cher porteur"
        language = lead.get("language") or "fr"
        prog_label = _label(programme)

        context = {"name": name, "programme": prog_label}
        subject, text, template_name, params = templates.render_lead_created(language, context)

        results: Dict[str, Any] = {}

        # --- WhatsApp ---
        phone = normalize_moroccan_phone(lead.get("telephone"))
        if phone:
            wa_msg = NotificationMessage(
                to=phone,
                language=language,
                text=text,
                template_name=template_name,
                template_params=params,
                in_24h_window=in_24h_window,
                opted_in=opted_in_whatsapp,
                metadata={"trigger": "lead_created", "programme": prog_label},
            )
            results["whatsapp"] = self._safe_send(self.whatsapp, wa_msg).to_dict()
        else:
            results["whatsapp"] = NotificationResult(
                channel="whatsapp", provider=self.whatsapp.name, status=Status.SKIPPED,
                detail="aucun téléphone exploitable",
            ).to_dict()

        # --- Email ---
        email_addr = (lead.get("email") or "").strip()
        if email_addr:
            em_msg = NotificationMessage(
                to=email_addr,
                language=language,
                subject=subject,
                text=text,
                metadata={"trigger": "lead_created", "programme": prog_label},
            )
            results["email"] = self._safe_send(self.email, em_msg).to_dict()
        else:
            results["email"] = NotificationResult(
                channel="email", provider=self.email.name, status=Status.SKIPPED,
                detail="aucune adresse email fournie",
            ).to_dict()

        logger.info(
            "[notifications] lead_created name=%s wa=%s email=%s",
            name, results["whatsapp"]["status"], results["email"]["status"],
        )
        return results

    # =====================================================================
    # Déclencheur 2 : changement d'étape CRM
    # =====================================================================
    def notify_stage_changed(
        self,
        lead: Dict[str, Any],
        old_stage: str,
        new_stage: str,
        *,
        programme: Optional[str] = None,
        opted_in_whatsapp: bool = False,
        in_24h_window: bool = False,
    ) -> Dict[str, Any]:
        """Notifie le porteur d'un changement d'étape CRM (transactionnel)."""
        name = (lead.get("name") or "").strip() or "cher porteur"
        language = lead.get("language") or "fr"
        prog_label = _label(programme)

        context = {
            "name": name,
            "programme": prog_label,
            "old_stage": old_stage,
            "new_stage": new_stage,
        }
        subject, text, template_name, params = templates.render_stage_changed(language, context)

        results: Dict[str, Any] = {"old_stage": old_stage, "new_stage": new_stage}

        phone = normalize_moroccan_phone(lead.get("telephone"))
        if phone:
            wa_msg = NotificationMessage(
                to=phone,
                language=language,
                text=text,
                template_name=template_name,
                template_params=params,
                in_24h_window=in_24h_window,
                opted_in=opted_in_whatsapp,
                metadata={"trigger": "stage_changed", "new_stage": new_stage},
            )
            results["whatsapp"] = self._safe_send(self.whatsapp, wa_msg).to_dict()
        else:
            results["whatsapp"] = NotificationResult(
                channel="whatsapp", provider=self.whatsapp.name, status=Status.SKIPPED,
                detail="aucun téléphone exploitable",
            ).to_dict()

        email_addr = (lead.get("email") or "").strip()
        if email_addr:
            em_msg = NotificationMessage(
                to=email_addr, language=language, subject=subject, text=text,
                metadata={"trigger": "stage_changed", "new_stage": new_stage},
            )
            results["email"] = self._safe_send(self.email, em_msg).to_dict()
        else:
            results["email"] = NotificationResult(
                channel="email", provider=self.email.name, status=Status.SKIPPED,
                detail="aucune adresse email fournie",
            ).to_dict()

        logger.info(
            "[notifications] stage_changed %s->%s wa=%s email=%s",
            old_stage, new_stage, results["whatsapp"]["status"], results["email"]["status"],
        )
        return results

    # =====================================================================
    # Déclencheur 3 : campagne marketing en masse
    # =====================================================================
    def send_campaign(
        self,
        recipients: List[Dict[str, Any]],
        message: Dict[str, Any],
        channel: str = "whatsapp",
    ) -> Dict[str, Any]:
        """Diffuse un message marketing à une liste de destinataires.

        Args:
            recipients: liste de dicts ``{name, telephone, email, language,
                programme, opted_in_whatsapp}``.
            message: sortie de ``POST /dashboard/marketing/message`` —
                ``{message, objet, cta, ...}``. On utilise ``objet`` comme
                sujet email et ``message`` (+ ``cta``) comme corps.
            channel: ``whatsapp`` ou ``email``.

        Conformité : pour WhatsApp, l'opt-in est respecté par destinataire
        et, hors fenêtre 24h, le fallback template par langue est utilisé.
        Les destinataires sans opt-in ressortent en ``skipped``.

        Returns:
            dict {sent, skipped, failed, disabled, total, results: [...]}.
        """
        channel = (channel or "whatsapp").lower()
        provider = self.whatsapp if channel == "whatsapp" else self.email

        base_text = (message.get("message") or "").strip()
        cta = (message.get("cta") or "").strip()
        subject = (message.get("objet") or "Station A").strip()
        body = base_text + (f"\n\n{cta}" if cta else "")

        results: List[Dict[str, Any]] = []
        counts = {s.value: 0 for s in Status}

        for r in recipients:
            language = r.get("language") or "fr"
            programme = r.get("programme")
            name = (r.get("name") or "").strip() or "cher porteur"

            # Fallback template (campagne) — utile pour WhatsApp hors fenêtre 24h.
            _, fb_text, template_name, params = templates.render_campaign(
                language, {"name": name, "programme": _label(programme)}
            )
            text_to_send = body or fb_text

            if channel == "whatsapp":
                phone = normalize_moroccan_phone(r.get("telephone"))
                if not phone:
                    res = NotificationResult(
                        channel="whatsapp", provider=provider.name, status=Status.SKIPPED,
                        detail="téléphone invalide",
                    )
                else:
                    msg = NotificationMessage(
                        to=phone,
                        language=language,
                        text=text_to_send,
                        template_name=template_name,
                        template_params=params,
                        in_24h_window=bool(r.get("in_24h_window", False)),
                        opted_in=bool(r.get("opted_in_whatsapp", False)),
                        metadata={"trigger": "campaign", "programme": _label(programme)},
                    )
                    res = self._safe_send(provider, msg)
            else:  # email
                email_addr = (r.get("email") or "").strip()
                if not email_addr:
                    res = NotificationResult(
                        channel="email", provider=provider.name, status=Status.SKIPPED,
                        detail="email manquant",
                    )
                else:
                    msg = NotificationMessage(
                        to=email_addr, language=language, subject=subject, text=text_to_send,
                        metadata={"trigger": "campaign", "programme": _label(programme)},
                    )
                    res = self._safe_send(provider, msg)

            counts[res.status.value] += 1
            entry = res.to_dict()
            entry["to"] = r.get("telephone") if channel == "whatsapp" else r.get("email")
            results.append(entry)

        logger.info(
            "[notifications] campaign channel=%s total=%d sent=%d skipped=%d failed=%d disabled=%d",
            channel, len(recipients), counts["sent"], counts["skipped"],
            counts["failed"], counts["disabled"],
        )
        return {
            "channel": channel,
            "total": len(recipients),
            "sent": counts["sent"],
            "skipped": counts["skipped"],
            "failed": counts["failed"],
            "disabled": counts["disabled"],
            "results": results,
        }


# Singleton partagé (comme get_client côté Odoo).
_service: Optional[NotificationService] = None


def get_service() -> NotificationService:
    """Retourne l'instance partagée du service de notifications."""
    global _service
    if _service is None:
        _service = NotificationService()
    return _service
