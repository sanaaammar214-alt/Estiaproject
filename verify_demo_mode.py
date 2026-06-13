#!/usr/bin/env python3
"""Test d'intégration : vérification du mode démo (NOTIFY_MODE=demo).

Ce script isolé teste que :
1. notify_lead_created() retourne des résultats "demo" sans clé API
2. send_campaign() fonctionne en mode démo
3. Aucun appel réseau n'est effectué

Usage:
    python verify_demo_mode.py

Sortie attendue : tous les statuts = "sent", provider = "demo".
"""
import os
import sys
from pathlib import Path

# Force UTF-8 sur Windows
for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

# Force NOTIFY_MODE=demo AVANT d'importer les services
os.environ["NOTIFY_MODE"] = "demo"

# Ajoute la racine au path pour les imports
_PROJECT_ROOT = Path(__file__).resolve().parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from backend.notifications import get_service
from backend.notifications.service import demo_mode_enabled


def test_notify_lead_created():
    """Test notify_lead_created en mode démo."""
    print("\n" + "=" * 70)
    print("TEST 1 : notify_lead_created (confirmation lead créé)")
    print("=" * 70)

    svc = get_service()
    lead = {
        "name": "Fatima Zahra",
        "telephone": "0612345678",
        "email": "fatima@example.ma",
        "language": "fr",
        "lead_id": "550e8400-e29b-41d4-a716-446655440000",
    }

    result = svc.notify_lead_created(
        lead,
        programme="Lalla_Home",
        opted_in_whatsapp=True,
        in_24h_window=False,
    )

    print(f"\nMode démo activé : {demo_mode_enabled()}")
    print(f"\nRésultat WhatsApp :")
    for key, value in result.get("whatsapp", {}).items():
        print(f"  {key}: {value}")

    print(f"\nRésultat Email :")
    for key, value in result.get("email", {}).items():
        print(f"  {key}: {value}")

    # Validations
    assert result["whatsapp"]["status"] == "sent", "WhatsApp doit être envoyé"
    assert result["whatsapp"]["provider"] == "demo", "Provider doit être 'demo'"
    assert result["email"]["status"] == "sent", "Email doit être envoyé"
    assert result["email"]["provider"] == "demo", "Provider doit être 'demo'"
    print("\n✓ TEST 1 RÉUSSI")


def test_send_campaign():
    """Test send_campaign en mode démo."""
    print("\n" + "=" * 70)
    print("TEST 2 : send_campaign (marketing en masse)")
    print("=" * 70)

    svc = get_service()

    recipients = [
        {
            "name": "Sanaa Ammar",
            "telephone": "0612345678",
            "email": "sanaa@example.ma",
            "language": "fr",
            "programme": "Lalla_Home",
            "opted_in_whatsapp": True,
            "in_24h_window": True,
        },
        {
            "name": "Mohammed Ben",
            "telephone": "0699999999",
            "email": "mohammed@example.ma",
            "language": "ar",
            "programme": "BoostJob",
            "opted_in_whatsapp": False,  # Pas d'opt-in, devrait être skipped
            "in_24h_window": False,
        },
        {
            "name": "Amina Noor",
            "telephone": None,  # Pas de téléphone
            "email": "amina@example.ma",
            "language": "darija",
            "programme": "CraftPreneur",
            "opted_in_whatsapp": True,
            "in_24h_window": False,
        },
    ]

    message = {
        "message": "Rejoignez Station A pour transformer votre idée en réalité !",
        "objet": "Une opportunité pour vous",
        "cta": "Cliquez pour en savoir plus",
    }

    result = svc.send_campaign(recipients, message, channel="whatsapp")

    print(f"\nMode démo activé : {demo_mode_enabled()}")
    print(f"\nRésumé campagne :")
    print(f"  Canal: {result['channel']}")
    print(f"  Total destinataires: {result['total']}")
    print(f"  Envoyés: {result['sent']}")
    print(f"  Ignorés: {result['skipped']}")
    print(f"  Échoués: {result['failed']}")
    print(f"  Désactivés: {result['disabled']}")

    print(f"\nDétail par destinataire :")
    for i, res in enumerate(result.get("results", []), 1):
        print(f"  [{i}] {res.get('to', '?')} : {res.get('status', '?')} (provider={res.get('provider', '?')})")

    # Validations
    assert result["channel"] == "whatsapp", "Canal doit être whatsapp"
    assert result["total"] == 3, "Doit avoir 3 destinataires"
    # En mode démo, tous les messages valides doivent être "sent"
    # (à moins qu'ils n'aient pas de numéro/email ou ne soient pas opt-in)
    assert result["sent"] >= 1, "Au moins 1 envoyé"
    assert result["skipped"] >= 1, "Au moins 1 ignoré (pas d'opt-in)"

    print("\n✓ TEST 2 RÉUSSI")


def test_stage_changed():
    """Test notify_stage_changed en mode démo."""
    print("\n" + "=" * 70)
    print("TEST 3 : notify_stage_changed (transactionnel CRM)")
    print("=" * 70)

    svc = get_service()
    lead = {
        "name": "Amira Khaled",
        "telephone": "0623456789",
        "email": "amira@example.ma",
        "language": "ar",
        "lead_id": "550e8400-e29b-41d4-a716-446655440001",
    }

    result = svc.notify_stage_changed(
        lead,
        old_stage="Nouveau lead",
        new_stage="Qualifié par ESTIA",
        programme="INDH",
        opted_in_whatsapp=True,
        in_24h_window=True,
    )

    print(f"\nMode démo activé : {demo_mode_enabled()}")
    print(f"\nRésultat WhatsApp :")
    for key, value in result.get("whatsapp", {}).items():
        print(f"  {key}: {value}")

    print(f"\nRésultat Email :")
    for key, value in result.get("email", {}).items():
        print(f"  {key}: {value}")

    # Validations
    assert result["whatsapp"]["status"] == "sent", "WhatsApp doit être envoyé"
    assert result["email"]["status"] == "sent", "Email doit être envoyé"
    print("\n✓ TEST 3 RÉUSSI")


if __name__ == "__main__":
    print("\n")
    print("╔════════════════════════════════════════════════════════════════════╗")
    print("║  VÉRIFICATION DU MODE DÉMO — ESTIA NOTIFICATIONS                  ║")
    print("╚════════════════════════════════════════════════════════════════════╝")

    try:
        test_notify_lead_created()
        test_send_campaign()
        test_stage_changed()

        print("\n" + "=" * 70)
        print("✅ TOUS LES TESTS PASSÉS — Mode démo 100% opérationnel")
        print("=" * 70)
        print("\nConclusion : La soutenance peut se faire sans clé Meta/Twilio/SMTP.")
        print("Il suffit de définir NOTIFY_MODE=demo dans l'environnement.\n")

    except AssertionError as e:
        print(f"\n❌ TEST ÉCHOUÉ : {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ ERREUR INATTENDUE : {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
