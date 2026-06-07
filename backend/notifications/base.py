"""Interfaces et types partagés du module notifications.

Conception (commentée pour la soutenance) :

* On expose une **interface unique** ``NotificationProvider.send(message)``
  qui renvoie un ``NotificationResult`` structuré. La façade
  ``NotificationService`` n'a donc rien à savoir du provider sous-jacent
  (Meta, Twilio, SMTP, Resend, Odoo Mail).
* ``NotificationMessage`` est un *DTO* immuable côté contenu, mais porte
  aussi des **drapeaux métier** propres à WhatsApp (``opted_in``,
  ``in_24h_window``, ``template_name``) car la conformité Meta est non
  négociable et doit pouvoir être contrôlée avant même l'envoi réseau.
* Les statuts sont volontairement à 4 valeurs : ``sent`` (succès),
  ``failed`` (erreur côté provider/réseau), ``skipped`` (refus côté
  politique : opt-in manquant, hors fenêtre sans template…) et
  ``disabled`` (configuration absente ; mode démo). Cela permet au
  dashboard d'afficher des compteurs significatifs.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


class Status(str, Enum):
    """Statuts possibles d'une notification.

    Hérite de ``str`` pour être directement sérialisable en JSON par
    FastAPI sans configuration supplémentaire.
    """

    SENT = "sent"
    SKIPPED = "skipped"
    FAILED = "failed"
    DISABLED = "disabled"


@dataclass
class NotificationMessage:
    """Message à envoyer (channel-agnostique).

    Attributes:
        to: Destinataire — numéro E.164 (WhatsApp) ou e-mail.
        language: Langue d'envoi (``fr`` / ``ar`` / ``darija``).
        text: Corps libre. Requis pour WhatsApp en fenêtre 24h et pour email.
        subject: Objet (email uniquement).
        template_name: Nom du template Meta pré-approuvé. Obligatoire
            hors fenêtre 24h pour WhatsApp ; ignoré pour les emails.
        template_params: Paramètres positionnels {{1}}, {{2}}… du template.
        in_24h_window: True si le destinataire a écrit au business
            dans les 24h (autorise un texte libre WhatsApp).
        opted_in: True si le destinataire a explicitement accepté de
            recevoir des notifications WhatsApp. Obligatoire pour Meta.
        metadata: Dict libre pour traçabilité (lead_id, programme, etc.).
    """

    to: str
    language: str = "fr"
    text: Optional[str] = None
    subject: Optional[str] = None
    template_name: Optional[str] = None
    template_params: List[str] = field(default_factory=list)
    in_24h_window: bool = False
    opted_in: bool = False
    metadata: Dict[str, str] = field(default_factory=dict)


@dataclass
class NotificationResult:
    """Résultat structuré d'un envoi.

    Toujours renvoyé — jamais d'exception remontée à l'API métier.
    """

    channel: str  # "whatsapp" | "email"
    provider: str  # "meta" | "twilio" | "smtp" | "resend" | "odoo" | "disabled"
    status: Status
    detail: str = ""
    external_id: Optional[str] = None

    def to_dict(self) -> Dict[str, object]:
        """Sérialisation explicite pour intégration dans une réponse JSON FastAPI."""
        return {
            "channel": self.channel,
            "provider": self.provider,
            "status": self.status.value,
            "detail": self.detail,
            "external_id": self.external_id,
        }


class NotificationProvider(ABC):
    """Interface commune à tous les providers (WhatsApp ou Email).

    Les implémentations DOIVENT :
        * ne JAMAIS lever d'exception depuis ``send`` — capturer tout et
          renvoyer ``NotificationResult(status=FAILED)``.
        * renvoyer ``status=DISABLED`` si la configuration est absente.
        * renvoyer ``status=SKIPPED`` quand une règle métier interdit
          l'envoi (ex. opt-in WhatsApp manquant).
    """

    name: str = "abstract"
    channel: str = "abstract"

    @abstractmethod
    def is_enabled(self) -> bool:
        """Vrai si la configuration nécessaire est présente."""

    @abstractmethod
    def send(self, message: NotificationMessage) -> NotificationResult:
        """Envoie le message. Ne lève JAMAIS d'exception."""

    def _disabled(self, detail: str = "configuration absente") -> NotificationResult:
        """Helper : construit un résultat ``disabled`` cohérent."""
        return NotificationResult(
            channel=self.channel, provider=self.name, status=Status.DISABLED, detail=detail
        )

    def _skipped(self, detail: str) -> NotificationResult:
        """Helper : construit un résultat ``skipped`` (règle métier)."""
        return NotificationResult(
            channel=self.channel, provider=self.name, status=Status.SKIPPED, detail=detail
        )

    def _failed(self, detail: str) -> NotificationResult:
        """Helper : construit un résultat ``failed`` (erreur technique)."""
        return NotificationResult(
            channel=self.channel, provider=self.name, status=Status.FAILED, detail=detail
        )

    def _sent(self, external_id: Optional[str] = None, detail: str = "") -> NotificationResult:
        """Helper : construit un résultat ``sent`` (envoi réussi)."""
        return NotificationResult(
            channel=self.channel,
            provider=self.name,
            status=Status.SENT,
            detail=detail,
            external_id=external_id,
        )
