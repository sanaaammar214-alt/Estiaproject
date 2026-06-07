"""Module de notifications ESTIA (WhatsApp + Email).

Pattern Strategy/Adapter : une interface ``NotificationProvider`` commune et
des providers concrets interchangeables via variables d'environnement
(``NOTIFY_WHATSAPP_PROVIDER``, ``NOTIFY_EMAIL_PROVIDER``).

Règle d'or du projet : aucun appel ne doit jamais lever d'exception vers
l'API métier — toutes les erreurs sont capturées et renvoyées comme
``NotificationResult(status="failed")`` ou ``status="disabled"`` quand la
configuration est absente.
"""
from backend.notifications.base import (
    NotificationMessage,
    NotificationProvider,
    NotificationResult,
    Status,
)
from backend.notifications.service import NotificationService, get_service

__all__ = [
    "NotificationMessage",
    "NotificationProvider",
    "NotificationResult",
    "NotificationService",
    "Status",
    "get_service",
]
