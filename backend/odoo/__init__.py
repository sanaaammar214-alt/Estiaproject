# Package d'intégration Odoo 17 (client JSON-RPC + synchronisation CRM).
from backend.odoo.client import OdooClient, OdooError, get_client

__all__ = ["OdooClient", "OdooError", "get_client"]
