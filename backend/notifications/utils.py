"""Utilitaires partagés du module notifications.

Centralise les règles transverses : normalisation E.164 (numéros marocains),
vérification basique d'email, et helpers réseau (POST JSON via urllib —
même approche que le client Odoo du projet, donc aucune dépendance pip
ajoutée).
"""
from __future__ import annotations

import json
import logging
import re
import urllib.error
import urllib.request
from typing import Any, Dict, Optional, Tuple

logger = logging.getLogger("stationa.notifications")

# Délai d'attente par défaut (secondes) — court pour ne pas bloquer l'API.
DEFAULT_TIMEOUT = 8

_DIGITS_RE = re.compile(r"\d+")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_moroccan_phone(raw: Optional[str]) -> Optional[str]:
    """Normalise un numéro marocain au format E.164 (sans le ``+``).

    Exemples :
        * ``0612345678``     -> ``212612345678``
        * ``+212 612 34...`` -> ``212612345678``
        * ``00212612345678`` -> ``212612345678``
        * ``612345678``      -> ``212612345678`` (manque le 0 initial)

    Retourne ``None`` si l'entrée est vide ou ne contient pas un nombre
    plausible de chiffres. On reste tolérant : un numéro non marocain
    déjà en E.164 (ex. ``33...``) est laissé tel quel.
    """
    if not raw:
        return None
    digits = "".join(_DIGITS_RE.findall(raw))
    if not digits:
        return None

    # 00XYZ... -> XYZ... (préfixe international à l'européenne)
    if digits.startswith("00"):
        digits = digits[2:]

    # 0XYZ... avec 9 chiffres derrière -> numéro marocain local sans indicatif.
    if digits.startswith("0") and len(digits) == 10:
        return "212" + digits[1:]

    # 9 chiffres sans 0 initial -> probablement un mobile marocain saisi sans 0.
    if len(digits) == 9 and digits[0] in "5678":
        return "212" + digits

    # Déjà en 212... -> on le garde.
    if digits.startswith("212") and len(digits) >= 11:
        return digits

    # Autre indicatif (33, 34, 1...) — on suppose que c'est déjà E.164.
    if 8 <= len(digits) <= 15:
        return digits

    return None


def is_valid_email(value: Optional[str]) -> bool:
    """Validation minimaliste — suffisante pour le triage côté provider."""
    if not value:
        return False
    return bool(_EMAIL_RE.match(value.strip()))


def post_json(
    url: str,
    payload: Dict[str, Any],
    *,
    headers: Optional[Dict[str, str]] = None,
    timeout: int = DEFAULT_TIMEOUT,
    auth: Optional[Tuple[str, str]] = None,
    form_encoded: bool = False,
) -> Tuple[int, Dict[str, Any]]:
    """POST minimaliste basé sur urllib (aucune dépendance pip).

    Renvoie ``(status_code, body)``. Si le corps n'est pas du JSON, ``body``
    est ``{"raw": "<texte>"}``.

    Args:
        form_encoded: True pour envoyer ``application/x-www-form-urlencoded``
            (utilisé par Twilio) au lieu d'``application/json``.

    Raises:
        urllib.error.URLError / ValueError : capturés par l'appelant et
            traduits en ``NotificationResult(status=FAILED)``.
    """
    if form_encoded:
        import urllib.parse  # import local : utilisé uniquement par Twilio.

        data = urllib.parse.urlencode(payload).encode("utf-8")
        content_type = "application/x-www-form-urlencoded"
    else:
        data = json.dumps(payload).encode("utf-8")
        content_type = "application/json"

    final_headers = {"Content-Type": content_type, "Accept": "application/json"}
    if headers:
        final_headers.update(headers)

    if auth is not None:
        import base64

        token = base64.b64encode(f"{auth[0]}:{auth[1]}".encode("utf-8")).decode("ascii")
        final_headers["Authorization"] = f"Basic {token}"

    request = urllib.request.Request(url, data=data, headers=final_headers, method="POST")

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status_code = response.getcode()
            raw = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        # On lit le corps d'erreur si possible : il contient souvent le motif Meta/Twilio.
        raw = ""
        try:
            raw = exc.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        body = _safe_json(raw)
        return exc.code, body

    return status_code, _safe_json(raw)


def _safe_json(raw: str) -> Dict[str, Any]:
    """Parse JSON en tolérant les réponses non-JSON."""
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            return parsed
        return {"data": parsed}
    except (json.JSONDecodeError, ValueError):
        return {"raw": raw}
