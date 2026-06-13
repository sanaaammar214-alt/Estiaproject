"""Synchronisation des leads ESTIA vers Odoo CRM (crm.lead) + rattachement analytique.

Source unique de vérité pour : la liste des programmes, leur pôle analytique,
les noms des comptes analytiques, les étapes CRM et la source UTM. Ces constantes
sont réutilisées par les scripts ``scripts/setup_odoo*.py`` et le dashboard.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from backend.odoo.client import OdooError, get_client

logger = logging.getLogger("stationa.odoo")

# --- Référentiel métier ------------------------------------------------------

ANALYTIC_PLAN_NAME = "Station A"

# Les 14 programmes (tokens alignés sur l'enum /profile, le moteur de
# recommandation rag/recommendation.py et le frontend).
PROGRAMMES: List[str] = [
    "Fikra", "CFYE", "Tamwil", "Wajed", "INDH", "INDH_Khemisset", "Fundpreneur_INDH",
    "Lalla_Home", "CraftPreneur", "BoostJob", "Robotika", "Digipreneur",
    "Twiza_Market", "Banque_projets",
]

# Pôle analytique de chaque programme.
POLE_BY_PROGRAMME: Dict[str, str] = {
    "Fikra": "B2G", "CFYE": "B2G", "INDH": "B2G", "INDH_Khemisset": "B2G",
    "Fundpreneur_INDH": "B2G", "Lalla_Home": "B2G", "Robotika": "B2G",
    "Banque_projets": "B2G",
    "Tamwil": "B2B/B2C", "Wajed": "B2B/B2C", "BoostJob": "B2B/B2C", "Digipreneur": "B2B/B2C",
    "CraftPreneur": "Twiza", "Twiza_Market": "Twiza",
}

# Nom du compte analytique par pôle (doit coïncider avec setup_odoo.py).
ANALYTIC_NAME_BY_POLE: Dict[str, str] = {
    "B2G": "B2G — Programmes publics",
    "B2B/B2C": "B2B/B2C — Formations et services",
    "Twiza": "Twiza — Marketplace et commissions",
}

# Étapes du pipeline CRM (dans l'ordre).
CRM_STAGES: List[str] = [
    "Nouveau lead",
    "Qualifié par ESTIA",
    "En cours de traitement",
    "Inscrit au programme",
    "Converti",
]

# Source UTM marquant les leads issus du chatbot.
SOURCE_NAME = "ESTIA Chatbot"


def pole_for_programme(programme: Optional[str]) -> Optional[str]:
    """Retourne le pôle analytique d'un programme (ou None si inconnu)."""
    if not programme:
        return None
    return POLE_BY_PROGRAMME.get(programme)


def _programme_label(programme: Optional[str]) -> str:
    """Libellé lisible d'un programme (underscores -> espaces)."""
    return (programme or "Programme").replace("_", " ")


def _find_or_create(client, model: str, domain: List[Any], values: Dict[str, Any]) -> int:
    """Retourne l'id d'un enregistrement correspondant au domaine, sinon le crée."""
    ids = client.call(model, "search", [domain], {"limit": 1})
    if ids:
        return int(ids[0])
    return int(client.call(model, "create", [values]))


def sync_lead(lead: Dict[str, Any], programme: Optional[str] = None) -> Dict[str, Any]:
    """Crée (ou rattache) le contact + le lead CRM dans Odoo pour un lead ESTIA.

    Args:
        lead: dict du lead (clés ``name``, ``telephone``, ``ville``, ``message``…).
        programme: token de programme (ex. ``Lalla_Home``) servant au pôle/tags.

    Returns:
        Un dict récapitulatif {lead_id, partner_id, pole, tag_ids, source_id}.

    Raises:
        OdooError: si Odoo est indisponible ou refuse une opération. L'appelant
            (endpoint /lead) intercepte cette erreur pour ne PAS bloquer le lead.
    """
    client = get_client()
    # Authentifie seulement si la session n'est pas déjà établie (le singleton est
    # partagé entre threads ; ré-authentifier à chaque lead muterait l'état commun).
    # Lève OdooError si Odoo est down -> géré par l'appelant.
    if client.uid is None:
        client.authenticate()

    name = (lead.get("name") or "Contact ESTIA").strip()
    phone = (lead.get("telephone") or "").strip() or False
    email = (lead.get("email") or "").strip() or False
    city = (lead.get("ville") or "").strip() or False
    pole = pole_for_programme(programme)

    # 1) Contact res.partner : recherche par téléphone, sinon création.
    partner_id: Optional[int] = None
    if phone:
        found = client.call("res.partner", "search", [[["phone", "=", phone]]], {"limit": 1})
        partner_id = int(found[0]) if found else None
    if partner_id is None:
        partner_id = int(client.call(
            "res.partner", "create", [{"name": name, "phone": phone, "email": email, "city": city}]
        ))

    # 2) Source UTM "ESTIA Chatbot".
    source_id = _find_or_create(client, "utm.source", [["name", "=", SOURCE_NAME]], {"name": SOURCE_NAME})

    # 3) Tags : un tag par programme + un tag par pôle (pour filtrer/agréger dans le CRM).
    tag_ids: List[int] = []
    for tag_name in [programme, pole]:
        if tag_name:
            tag_ids.append(_find_or_create(client, "crm.tag", [["name", "=", tag_name]], {"name": tag_name}))

    # 4) Compte analytique du pôle (créé par setup_odoo.py) — pour la traçabilité.
    analytic_id: Optional[int] = None
    if pole:
        accounts = client.call(
            "account.analytic.account", "search",
            [[["name", "=", ANALYTIC_NAME_BY_POLE[pole]]]], {"limit": 1},
        )
        analytic_id = int(accounts[0]) if accounts else None

    # 5) Création du lead crm.lead.
    description = (lead.get("message") or "").strip()
    if pole:
        # crm.lead n'a pas de champ analytique standard : on trace le pôle ici.
        description = (description + f"\n\n[ESTIA] Pôle analytique : {pole}").strip()

    values: Dict[str, Any] = {
        "name": f"Lead ESTIA — {_programme_label(programme)} — {name}",
        "contact_name": name,
        "partner_id": partner_id,
        "phone": phone,
        "email_from": email,
        "city": city,
        "description": description or False,
        "type": "lead",
    }
    if source_id:
        values["source_id"] = source_id
    if tag_ids:
        values["tag_ids"] = [(6, 0, tag_ids)]

    stage_ids = client.call("crm.stage", "search",
        [[["name", "=", "Qualifié par ESTIA"]]])
    if stage_ids:
        values["stage_id"] = stage_ids[0]

    lead_id = int(client.call("crm.lead", "create", [values]))

    # 6) Tentative de rattachement analytique direct (champ non standard sur crm.lead).
    #    Si le champ n'existe pas, on ignore : le pôle reste porté par le tag + la description.
    if analytic_id:
        try:
            client.call("crm.lead", "write", [[lead_id], {"analytic_account_id": analytic_id}])
        except OdooError:
            logger.info(
                "crm.lead sans champ 'analytic_account_id' : pôle %s conservé via tag/description.",
                pole,
            )

    logger.info(
        "[odoo] crm.lead créé id=%s (partner=%s, pôle=%s, programme=%s).",
        lead_id, partner_id, pole, programme,
    )
    return {
        "lead_id": lead_id,
        "partner_id": partner_id,
        "pole": pole,
        "tag_ids": tag_ids,
        "source_id": source_id,
    }


def update_lead_stage(odoo_lead_id: int, new_stage: str) -> Dict[str, Any]:
    """Déplace un lead Odoo vers une nouvelle étape du pipeline CRM.

    Args:
        odoo_lead_id: ID du crm.lead à modifier.
        new_stage: nom de l'étape cible (doit être dans CRM_STAGES).

    Returns:
        {"ok": True, "old_stage": str, "new_stage": str} en cas de succès.
        {"ok": False, "error": "description"} en cas d'erreur.

    Ne lève jamais d'exception.
    """
    try:
        client = get_client()
        if client.uid is None:
            client.authenticate()

        # Vérifier que new_stage est dans les étapes valides.
        if new_stage not in CRM_STAGES:
            return {
                "ok": False,
                "error": f"Étape '{new_stage}' inconnue. Étapes valides : {', '.join(CRM_STAGES)}"
            }

        # Lire l'étape actuelle du lead.
        lead_data = client.call("crm.lead", "read", [[odoo_lead_id], ["stage_id"]])
        if not lead_data:
            return {"ok": False, "error": f"Lead {odoo_lead_id} introuvable"}

        old_stage_id = lead_data[0].get("stage_id")
        old_stage_name = None
        if old_stage_id:
            # old_stage_id est une liste [id, name] ou un id seul selon Odoo.
            stage_id_val = old_stage_id[0] if isinstance(old_stage_id, (list, tuple)) else old_stage_id
            stage_data = client.call("crm.stage", "read", [[stage_id_val], ["name"]])
            if stage_data:
                old_stage_name = stage_data[0].get("name", "Inconnu")

        # Chercher l'id de la crm.stage avec le nom demandé.
        stage_ids = client.call("crm.stage", "search", [[["name", "=", new_stage]]])
        if not stage_ids:
            return {"ok": False, "error": f"Étape '{new_stage}' inexistante dans Odoo"}

        new_stage_id = int(stage_ids[0])

        # Écrire le nouveau stage_id.
        client.call("crm.lead", "write", [[odoo_lead_id], {"stage_id": new_stage_id}])

        logger.info(
            "[odoo] lead %s : étape '%s' → '%s'",
            odoo_lead_id, old_stage_name or "?", new_stage
        )
        return {
            "ok": True,
            "old_stage": old_stage_name or "Inconnu",
            "new_stage": new_stage
        }

    except OdooError as exc:
        return {"ok": False, "error": f"OdooError : {exc}"}
    except Exception as exc:
        logger.warning("[odoo] update_lead_stage échoué : %s", exc)
        return {"ok": False, "error": f"Erreur interne : {exc}"}
