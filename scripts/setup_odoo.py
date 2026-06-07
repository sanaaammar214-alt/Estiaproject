"""Initialisation Odoo pour Station A : plan analytique, comptes analytiques et étapes CRM.

Idempotent : ne crée que ce qui n'existe pas encore. Chaque opération est isolée
par un try/except pour que l'absence d'un module (ex. Analytique) n'interrompe pas
le reste du script.

Lancement :
    python scripts/setup_odoo.py
"""
from __future__ import annotations

import os
import sys

# Permet l'exécution directe (python scripts/setup_odoo.py) en ajoutant la racine projet.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.odoo.client import OdooClient, OdooError  # noqa: E402
from backend.odoo.crm import (  # noqa: E402
    ANALYTIC_NAME_BY_POLE,
    ANALYTIC_PLAN_NAME,
    CRM_STAGES,
    SOURCE_NAME,
)


def ensure(client: OdooClient, model: str, domain: list, values: dict, label: str) -> int:
    """Crée l'enregistrement s'il n'existe pas (recherche par ``domain``) ; affiche le résultat."""
    existing = client.call(model, "search", [domain], {"limit": 1})
    if existing:
        print(f"  • {label} : déjà présent (id={existing[0]})")
        return int(existing[0])
    new_id = int(client.call(model, "create", [values]))
    print(f"  ✓ {label} : créé (id={new_id})")
    return new_id


def main() -> int:
    client = OdooClient()
    print(f"→ Connexion à Odoo : {client.url} (db={client.db}, user={client.username})")
    try:
        client.authenticate()
        print("✓ Connexion Odoo OK")
    except OdooError as exc:
        print(f"✗ Connexion Odoo échouée : {exc}")
        return 1

    # 1) Plan analytique "Station A" + 2) comptes analytiques par pôle.
    print("\n[1/3] Plan & comptes analytiques")
    try:
        plan_id = ensure(
            client, "account.analytic.plan",
            [["name", "=", ANALYTIC_PLAN_NAME]], {"name": ANALYTIC_PLAN_NAME},
            f"Plan analytique « {ANALYTIC_PLAN_NAME} »",
        )
        for pole, account_name in ANALYTIC_NAME_BY_POLE.items():
            ensure(
                client, "account.analytic.account",
                [["name", "=", account_name]],
                {"name": account_name, "plan_id": plan_id},
                f"Compte analytique {pole} (« {account_name} »)",
            )
    except OdooError as exc:
        print(f"  ✗ Analytique ignoré : {exc}\n    (le module « Analytique » est-il installé ?)")

    # 3) Étapes du pipeline CRM.
    print("\n[2/3] Étapes CRM")
    try:
        for sequence, stage_name in enumerate(CRM_STAGES, start=1):
            ensure(
                client, "crm.stage",
                [["name", "=", stage_name]],
                {"name": stage_name, "sequence": sequence},
                f"Étape « {stage_name} »",
            )
    except OdooError as exc:
        print(f"  ✗ Étapes CRM ignorées : {exc}\n    (le module « CRM » est-il installé ?)")

    # Bonus : source UTM utilisée par /lead et le dashboard.
    print("\n[3/3] Source UTM")
    try:
        ensure(
            client, "utm.source",
            [["name", "=", SOURCE_NAME]], {"name": SOURCE_NAME},
            f"Source « {SOURCE_NAME} »",
        )
    except OdooError as exc:
        print(f"  ✗ Source UTM ignorée : {exc}")

    print("\n✓ Setup terminé.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
