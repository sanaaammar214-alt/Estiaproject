#!/usr/bin/env python
"""Test end-to-end du module de notifications ESTIA.

Crée un lead factice (opt-in WhatsApp + email valide) et déclenche les quatre
scénarios métier, en affichant le statut de chaque canal. Fonctionne dans les
trois modes :

* ``NOTIFY_MODE=demo``           → tout ressort « sent » (provider ``demo``),
                                   aucun appel réseau (idéal soutenance).
* providers configurés (clés)    → envoi RÉEL (WhatsApp Meta/Twilio, Email).
* aucune config                  → tout ressort « disabled » / « skipped »
                                   (prouve la dégradation gracieuse).

Usage :
    python scripts/test_notifications.py

Variables d'environnement utiles (sinon valeurs par défaut) :
    TEST_PHONE      numéro de test au format marocain (def. 0612345678)
    TEST_EMAIL      email de test                     (def. test@stationa.ma)
    TEST_NAME       nom du porteur factice            (def. Sanaa Ammar)
    TEST_PROGRAMME  token de programme                (def. Lalla_Home)
    TEST_LANG       fr | ar | darija                  (def. fr)

⚠ En mode réel, utilisez VOTRE propre numéro (sandbox Meta/Twilio) et un email
   que vous contrôlez : un vrai message partira.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Console Windows (cp1252) : on force UTF-8 pour afficher emojis + arabe sans planter.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")  # Python 3.7+
    except (AttributeError, ValueError):
        pass

# Permet d'exécuter le script depuis n'importe où (ajoute la racine projet au path).
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

# Charge .env si python-dotenv est disponible (sinon on lit l'environnement tel quel).
try:
    from dotenv import load_dotenv

    load_dotenv(_PROJECT_ROOT / ".env")
except ImportError:
    pass

from backend.notifications import get_service  # noqa: E402
from backend.notifications.service import demo_mode_enabled  # noqa: E402


def _fake_lead() -> dict:
    return {
        "name": os.getenv("TEST_NAME", "Sanaa Ammar"),
        "telephone": os.getenv("TEST_PHONE", "0612345678"),
        "email": os.getenv("TEST_EMAIL", "test@stationa.ma"),
        "language": os.getenv("TEST_LANG", "fr"),
        "lead_id": "00000000-0000-0000-0000-000000000001",
    }


def _print_channel(label: str, res: dict) -> None:
    status = (res or {}).get("status", "—")
    provider = (res or {}).get("provider", "—")
    detail = (res or {}).get("detail", "")
    icon = {"sent": "✅", "skipped": "⏭️", "failed": "❌", "disabled": "🚫"}.get(status, "•")
    print(f"   {icon} {label:9s} : {status:9s} (provider={provider}) {detail}")


def main() -> int:
    programme = os.getenv("TEST_PROGRAMME", "Lalla_Home")
    lead = _fake_lead()
    svc = get_service()

    print("=" * 68)
    print("  ESTIA — Test end-to-end des notifications")
    print("=" * 68)
    print(f"  Mode démo        : {'OUI (NOTIFY_MODE=demo)' if demo_mode_enabled() else 'non'}")
    print(f"  Provider WhatsApp: {svc.whatsapp.name} (enabled={svc.whatsapp.is_enabled()})")
    print(f"  Provider Email   : {svc.email.name} (enabled={svc.email.is_enabled()})")
    print(f"  Destinataire     : {lead['name']} | {lead['telephone']} | {lead['email']}")
    print(f"  Programme/Langue : {programme} / {lead['language']}")
    print("-" * 68)

    # 1) Lead créé
    print("\n[1] notify_lead_created (confirmation)")
    r1 = svc.notify_lead_created(lead, programme=programme, opted_in_whatsapp=True)
    _print_channel("whatsapp", r1.get("whatsapp"))
    _print_channel("email", r1.get("email"))

    # 2) Changement d'étape
    print("\n[2] notify_stage_changed (transactionnel)")
    r2 = svc.notify_stage_changed(
        lead, old_stage="Nouveau lead", new_stage="En cours de traitement",
        programme=programme, opted_in_whatsapp=True, in_24h_window=True,
    )
    _print_channel("whatsapp", r2.get("whatsapp"))
    _print_channel("email", r2.get("email"))

    # 3) Présélection
    print("\n[3] notify_lead_qualified (checklist + Calendly)")
    r3 = svc.notify_lead_qualified(lead, programme=programme, opted_in_whatsapp=True, in_24h_window=True)
    _print_channel("whatsapp", r3.get("whatsapp"))
    _print_channel("email", r3.get("email"))

    # 4) Campagne (WhatsApp)
    print("\n[4] send_campaign (marketing, WhatsApp)")
    summary = svc.send_campaign(
        [{**lead, "opted_in_whatsapp": True, "in_24h_window": True, "programme": programme}],
        {"message": "Découvrez nos ateliers gratuits cette semaine !", "objet": "Station A", "cta": "Répondez OUI"},
        channel="whatsapp",
    )
    print(
        f"   total={summary['total']} sent={summary['sent']} "
        f"skipped={summary['skipped']} failed={summary['failed']} disabled={summary['disabled']}"
    )

    print("\n" + "=" * 68)
    print("  Test terminé. Aucune exception = dégradation gracieuse respectée.")
    print("=" * 68)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
