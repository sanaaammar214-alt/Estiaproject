"""Client JSON-RPC minimal pour Odoo 17 (sans dépendance externe).

Conçu pour la dégradation gracieuse : l'import ne lève JAMAIS d'erreur même si
Odoo est indisponible ou si les variables d'environnement manquent. Les erreurs
(connexion, authentification, RPC) ne surviennent qu'au moment de l'appel et
sont remontées sous forme d'``OdooError`` à intercepter par l'appelant.

Configuration lue depuis l'environnement / .env :
    ODOO_URL (défaut http://localhost:8069), ODOO_DB, ODOO_USERNAME, ODOO_PASSWORD.
"""
from __future__ import annotations

import json
import logging
import os
import threading
import urllib.error
import urllib.request
from typing import Any, List, Optional

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # python-dotenv absent : on lit l'environnement tel quel.
    pass

logger = logging.getLogger("stationa.odoo")

# Délai d'attente réseau par défaut (secondes) — court pour ne pas bloquer l'API.
DEFAULT_TIMEOUT = 10


class OdooError(RuntimeError):
    """Erreur côté Odoo : connexion impossible, auth refusée ou appel RPC en échec."""


class OdooClient:
    """Petit client JSON-RPC pour Odoo (endpoint ``/jsonrpc``).

    Exemple :
        client = OdooClient()
        client.authenticate()                       # -> uid
        partners = client.call("res.partner", "search_read", [[]], {"limit": 5})
    """

    def __init__(
        self,
        url: Optional[str] = None,
        db: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        timeout: int = DEFAULT_TIMEOUT,
    ) -> None:
        self.url = (url or os.getenv("ODOO_URL") or "http://localhost:8069").rstrip("/")
        self.db = db or os.getenv("ODOO_DB") or "stationa"
        # Identifiants : aucun défaut codé en dur (pas de "admin/admin" silencieux).
        # Absents -> l'authentification lèvera OdooError, gérée par l'appelant.
        self.username = username or os.getenv("ODOO_USERNAME") or ""
        self.password = password or os.getenv("ODOO_PASSWORD") or ""
        if not (self.username and self.password):
            logger.warning(
                "Identifiants Odoo absents (ODOO_USERNAME / ODOO_PASSWORD) — "
                "l'authentification échouera tant qu'ils ne sont pas fournis."
            )
        self.timeout = timeout
        self.uid: Optional[int] = None

    # -- Transport JSON-RPC bas niveau ------------------------------------
    def _jsonrpc(self, service: str, method: str, args: List[Any]) -> Any:
        """Effectue un appel JSON-RPC ``/jsonrpc`` et renvoie ``result``.

        Raises:
            OdooError: connexion impossible, réponse invalide ou erreur RPC.
        """
        payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "id": 1,
            "params": {"service": service, "method": method, "args": args},
        }
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.url}/jsonrpc",
            data=data,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            # Connexion refusée / hôte injoignable -> Odoo probablement éteint.
            raise OdooError(f"Connexion Odoo impossible ({self.url}) : {exc}") from exc
        except (TimeoutError, OSError, ValueError) as exc:
            raise OdooError(f"Erreur réseau/réponse Odoo : {exc}") from exc

        if isinstance(body, dict) and body.get("error"):
            err = body["error"]
            message = (
                (err.get("data") or {}).get("message")
                or err.get("message")
                or json.dumps(err)
            )
            raise OdooError(f"Erreur RPC Odoo : {message}")
        return body.get("result") if isinstance(body, dict) else None

    # -- API publique ------------------------------------------------------
    def authenticate(
        self,
        db: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
    ) -> int:
        """Authentifie l'utilisateur et mémorise l'``uid`` pour les appels suivants.

        Les paramètres sont optionnels : à défaut, la configuration de l'instance
        (issue de l'environnement) est utilisée.

        Returns:
            L'identifiant utilisateur Odoo (uid).

        Raises:
            OdooError: si l'authentification échoue (db/login/mot de passe).
        """
        db = db or self.db
        username = username or self.username
        password = password or self.password

        uid = self._jsonrpc("common", "authenticate", [db, username, password, {}])
        if not uid:
            raise OdooError(
                "Authentification Odoo échouée — vérifiez ODOO_DB / ODOO_USERNAME / ODOO_PASSWORD."
            )
        self.uid, self.db, self.username, self.password = uid, db, username, password
        logger.info("Connexion Odoo OK (db=%s, uid=%s).", db, uid)
        return uid

    def call(
        self,
        model: str,
        method: str,
        args: Optional[List[Any]] = None,
        kwargs: Optional[dict] = None,
    ) -> Any:
        """Appelle ``execute_kw`` sur un modèle Odoo (authentifie au besoin).

        Args:
            model: nom du modèle Odoo (ex. ``crm.lead``).
            method: méthode ORM (``search``, ``create``, ``write``, ``read_group``…).
            args: arguments positionnels de la méthode.
            kwargs: arguments nommés (ex. ``{"limit": 1}``).

        Raises:
            OdooError: en cas d'erreur de connexion ou côté Odoo.
        """
        if self.uid is None:
            self.authenticate()
        return self._jsonrpc(
            "object",
            "execute_kw",
            [self.db, self.uid, self.password, model, method, args or [], kwargs or {}],
        )


# Singleton pratique partagé par l'API et les scripts.
_client: Optional[OdooClient] = None
_client_lock = threading.Lock()


def get_client() -> OdooClient:
    """Retourne une instance partagée d'``OdooClient`` (créée à la demande).

    Création protégée par un verrou : les endpoints FastAPI synchrones tournent
    dans un pool de threads, deux requêtes concurrentes pourraient sinon
    initialiser deux clients.
    """
    global _client
    if _client is None:
        with _client_lock:
            if _client is None:
                _client = OdooClient()
    return _client
