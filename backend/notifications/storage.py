"""Journalisation optionnelle des notifications dans PostgreSQL.

Chaque envoi (réel, démo, ignoré ou désactivé) peut être tracé dans la table
``stationa_notifications`` (cf. ``scripts/notifications_schema.sql``). Cette
couche est **100 % optionnelle** et respecte la règle d'or du projet :

* si ``psycopg2`` n'est pas installé → no-op silencieux ;
* si aucune base n'est configurée (``NOTIFY_DB_URL`` / ``DATABASE_URL``) → no-op ;
* toute erreur d'insertion est capturée et journalisée, jamais propagée.

L'objectif est de ne JAMAIS bloquer ni faire échouer un envoi à cause de la
journalisation. La base visée est celle d'Odoo (même PostgreSQL), mais n'importe
quelle instance PostgreSQL convient.
"""
from __future__ import annotations

import logging
import os
import uuid
from typing import Optional

from backend.notifications.base import NotificationMessage, NotificationResult

logger = logging.getLogger("stationa.notifications")

# Délai de connexion court : on ne bloque jamais l'API pour journaliser.
_CONNECT_TIMEOUT = 5

_INSERT_SQL = (
    "INSERT INTO stationa_notifications "
    "(lead_id, channel, provider, status, detail, external_id) "
    "VALUES (%s, %s, %s, %s, %s, %s)"
)


def _dsn() -> Optional[str]:
    """DSN PostgreSQL : ``NOTIFY_DB_URL`` prioritaire, sinon ``DATABASE_URL``.

    Exemple : ``postgresql://odoo:odoo@localhost:5432/stationa``.
    """
    return os.getenv("NOTIFY_DB_URL") or os.getenv("DATABASE_URL") or None


def is_enabled() -> bool:
    """Vrai si une base est configurée (la disponibilité réelle est testée à l'insert)."""
    return bool(_dsn())


def _coerce_uuid(value: Optional[object]) -> Optional[str]:
    """Renvoie ``value`` si c'est un UUID valide, sinon ``None``.

    La colonne ``lead_id`` est de type UUID ; un identifiant Odoo numérique ou
    une chaîne invalide est donc stocké comme ``NULL`` plutôt que de faire
    échouer l'insertion.
    """
    if not value:
        return None
    try:
        return str(uuid.UUID(str(value)))
    except (ValueError, AttributeError, TypeError):
        return None


def log_notification(message: NotificationMessage, result: NotificationResult) -> None:
    """Insère une ligne de trace pour un envoi. Ne lève jamais.

    Args:
        message: le message tenté (sa ``metadata`` peut porter ``lead_id``).
        result: le résultat structuré renvoyé par le provider.
    """
    dsn = _dsn()
    if not dsn:
        return  # journalisation désactivée — comportement par défaut.

    try:
        import psycopg2  # import paresseux : dépendance optionnelle.
    except Exception:  # pragma: no cover - dépend de l'environnement
        logger.debug("[notifications/storage] psycopg2 absent — journalisation ignorée.")
        return

    lead_id = _coerce_uuid((message.metadata or {}).get("lead_id"))
    detail = (result.detail or "")[:1000]

    try:
        conn = psycopg2.connect(dsn, connect_timeout=_CONNECT_TIMEOUT)
        try:
            with conn:  # transaction (commit/rollback automatique)
                with conn.cursor() as cur:
                    cur.execute(
                        _INSERT_SQL,
                        (
                            lead_id,
                            result.channel,
                            result.provider,
                            result.status.value,
                            detail,
                            result.external_id,
                        ),
                    )
        finally:
            conn.close()
    except Exception as exc:  # filet de sécurité — la journalisation ne casse jamais l'envoi.
        logger.warning("[notifications/storage] insertion échouée : %s", exc)
