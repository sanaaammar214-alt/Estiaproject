"""Configuration comptable Odoo pour Station A : journal de ventes, produits par
pôle et règles d'affectation analytique automatique.

Prérequis : avoir lancé d'abord ``scripts/setup_odoo.py`` (crée les comptes
analytiques) et disposer des modules « Comptabilité » et « Analytique ».
Idempotent et tolérant aux erreurs (chaque section isolée).

Lancement :
    python scripts/setup_odoo_accounting.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.odoo.client import OdooClient, OdooError  # noqa: E402
from backend.odoo.crm import ANALYTIC_NAME_BY_POLE  # noqa: E402

JOURNAL_NAME = "Station A — Ventes"
JOURNAL_CODE = "STAV"

# Produit -> pôle analytique (clé de ANALYTIC_NAME_BY_POLE).
PRODUCTS = [
    ("Programme B2G", "B2G"),
    ("Formation B2B", "B2B/B2C"),
    ("Commission Twiza", "Twiza"),
]


def ensure(client: OdooClient, model: str, domain: list, values: dict, label: str) -> int:
    """Crée l'enregistrement s'il n'existe pas ; affiche le résultat."""
    existing = client.call(model, "search", [domain], {"limit": 1})
    if existing:
        print(f"  • {label} : déjà présent (id={existing[0]})")
        return int(existing[0])
    new_id = int(client.call(model, "create", [values]))
    print(f"  ✓ {label} : créé (id={new_id})")
    return new_id


def main() -> int:
    client = OdooClient()
    print(f"→ Connexion à Odoo : {client.url} (db={client.db})")
    try:
        client.authenticate()
        print("✓ Connexion Odoo OK")
    except OdooError as exc:
        print(f"✗ Connexion Odoo échouée : {exc}")
        return 1

    # 1) Journal des ventes.
    print("\n[1/3] Journal des ventes")
    try:
        ensure(
            client, "account.journal",
            [["code", "=", JOURNAL_CODE]],
            {"name": JOURNAL_NAME, "code": JOURNAL_CODE, "type": "sale"},
            f"Journal « {JOURNAL_NAME} »",
        )
    except OdooError as exc:
        print(f"  ✗ Journal ignoré : {exc}\n    (module « Comptabilité » installé ?)")

    # Récupération des comptes analytiques créés par setup_odoo.py.
    account_id_by_pole: dict[str, int] = {}
    try:
        for pole, account_name in ANALYTIC_NAME_BY_POLE.items():
            ids = client.call(
                "account.analytic.account", "search",
                [[["name", "=", account_name]]], {"limit": 1},
            )
            if ids:
                account_id_by_pole[pole] = int(ids[0])
            else:
                print(f"  ! Compte analytique introuvable pour {pole} — lancez d'abord setup_odoo.py")
    except OdooError as exc:
        print(f"  ✗ Lecture des comptes analytiques impossible : {exc}")

    # 2) Produits par pôle + 3) règle d'affectation analytique automatique.
    print("\n[2/3] Produits par pôle")
    product_ids: dict[str, int] = {}
    for product_name, pole in PRODUCTS:
        try:
            tmpl_id = ensure(
                client, "product.template",
                [["name", "=", product_name]],
                {"name": product_name, "type": "service", "list_price": 0.0},
                f"Produit « {product_name} » ({pole})",
            )
            product_ids[product_name] = tmpl_id
        except OdooError as exc:
            print(f"  ✗ Produit « {product_name} » ignoré : {exc}")

    print("\n[3/3] Règles d'affectation analytique automatique")
    for product_name, pole in PRODUCTS:
        tmpl_id = product_ids.get(product_name)
        analytic_id = account_id_by_pole.get(pole)
        if not tmpl_id or not analytic_id:
            print(f"  ! Règle « {product_name} » → {pole} ignorée (produit ou compte manquant)")
            continue
        try:
            # La règle de distribution cible une variante (product.product).
            variants = client.call(
                "product.product", "search",
                [[["product_tmpl_id", "=", tmpl_id]]], {"limit": 1},
            )
            if not variants:
                print(f"  ! Variante introuvable pour « {product_name} »")
                continue
            variant_id = int(variants[0])
            ensure(
                client, "account.analytic.distribution.model",
                [["product_id", "=", variant_id]],
                {"product_id": variant_id, "analytic_distribution": {str(analytic_id): 100}},
                f"Règle « {product_name} » → {pole} (100 %)",
            )
        except OdooError as exc:
            print(f"  ✗ Règle « {product_name} » ignorée : {exc}\n    (module « Analytique » installé ?)")

    print("\n✓ Configuration comptable terminée.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
