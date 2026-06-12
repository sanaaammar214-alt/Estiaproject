"""Routeur FastAPI : tableau de bord ESTIA (statistiques, leads, prédictions, marketing IA).

Endpoints :
    GET  /dashboard/stats              — agrégats des leads (pôle / programme / mois)
    GET  /dashboard/leads              — derniers leads (filtrables par pôle / programme)
    GET  /dashboard/predictions        — prévisions simples + alertes
    POST /dashboard/marketing/message  — génère un message marketing via l'API Claude

Dégradation gracieuse partout : si Odoo (ou Claude) est indisponible, on renvoie
des valeurs neutres + un indicateur, jamais d'erreur 500.
"""
from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from backend.odoo.client import OdooError, get_client
from backend.odoo.crm import PROGRAMMES, SOURCE_NAME

logger = logging.getLogger("stationa.api")

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

# Pôles analytiques et leur clé JSON (B2B/B2C -> B2B_B2C pour une clé propre).
POLES = ["B2G", "B2B/B2C", "Twiza"]
POLE_JSON_KEY = {"B2G": "B2G", "B2B/B2C": "B2B_B2C", "Twiza": "Twiza"}

# Traduction des étapes CRM Odoo (parfois en anglais) vers leurs libellés FR.
# Appliqué au champ « statut » de chaque lead renvoyé par /dashboard/leads.
STAGE_LABELS = {
    "New": "Nouveau lead",
    "Qualified": "Qualifié par ESTIA",
    "In Progress": "En cours de traitement",
    "Enrolled": "Inscrit au programme",
    "Won": "Converti",
}

# Domaine de base : on ne considère que les leads issus du chatbot ESTIA.
_BASE_DOMAIN = [["source_id.name", "=", SOURCE_NAME]]

# Modèle Claude pour la génération marketing.
# NB : le brief demandait "claude-sonnet-4-20250514" (snapshot daté, déprécié) ;
# on utilise l'identifiant Sonnet actuel équivalent.
CLAUDE_MODEL = "claude-sonnet-4-6"


# =============================================================================
# 1) GET /dashboard/stats — agrégats
# =============================================================================

def _empty_stats(odoo_disponible: bool, message: Optional[str] = None) -> Dict[str, Any]:
    """Structure de réponse par défaut (tous compteurs à zéro)."""
    stats: Dict[str, Any] = {
        "total_leads": 0,
        "leads_par_pole": {POLE_JSON_KEY[p]: 0 for p in POLES},
        "leads_par_programme": {prog: 0 for prog in PROGRAMMES},
        "leads_par_mois": [],
        "taux_conversion": 0.0,
        "odoo_disponible": odoo_disponible,
    }
    if message:
        stats["message"] = message
    return stats


@router.get("/stats")
def dashboard_stats() -> Dict[str, Any]:
    """Agrège les leads ESTIA (source « ESTIA Chatbot ») depuis Odoo CRM."""
    client = get_client()
    base = _BASE_DOMAIN

    try:
        total = int(client.call("crm.lead", "search_count", [base]))

        # Répartition par pôle (tag portant le nom du pôle).
        leads_par_pole: Dict[str, int] = {}
        for pole in POLES:
            count = int(client.call("crm.lead", "search_count", [base + [["tag_ids.name", "=", pole]]]))
            leads_par_pole[POLE_JSON_KEY[pole]] = count

        # Répartition par programme (tag portant le token du programme).
        leads_par_programme: Dict[str, int] = {}
        for programme in PROGRAMMES:
            leads_par_programme[programme] = int(
                client.call("crm.lead", "search_count", [base + [["tag_ids.name", "=", programme]]])
            )

        # Répartition par mois (regroupement Odoo).
        leads_par_mois = []
        try:
            groups = client.call(
                "crm.lead", "read_group",
                [base, ["create_date"], ["create_date:month"]], {"lazy": False},
            )
            for group in groups:
                leads_par_mois.append(
                    {"mois": group.get("create_date:month"), "count": int(group.get("__count", 0))}
                )
        except OdooError:
            leads_par_mois = []

        # Taux de conversion = leads à l'étape « Converti » / total.
        convertis = int(
            client.call("crm.lead", "search_count", [base + [["stage_id.name", "=", "Converti"]]])
        )
        taux_conversion = round(convertis / total, 4) if total else 0.0

        return {
            "total_leads": total,
            "leads_par_pole": leads_par_pole,
            "leads_par_programme": leads_par_programme,
            "leads_par_mois": leads_par_mois,
            "taux_conversion": taux_conversion,
            "odoo_disponible": True,
        }
    except OdooError as exc:
        logger.warning("[dashboard] Odoo indisponible : %s", exc)
        return _empty_stats(False, str(exc))


# =============================================================================
# 2) GET /dashboard/leads — derniers leads
# =============================================================================

def _tag_name_map(client, tag_ids: List[int]) -> Dict[int, str]:
    """Résout les ids de tags crm.tag en noms (un seul appel)."""
    if not tag_ids:
        return {}
    rows = client.call("crm.tag", "read", [list(tag_ids), ["name"]])
    return {int(r["id"]): r.get("name", "") for r in rows}


@router.get("/leads")
def dashboard_leads(
    limite: int = Query(20, ge=1, le=200, description="Nombre max de leads renvoyés."),
    pole: Optional[str] = Query(None, description="Filtre pôle (B2G, B2B/B2C, Twiza)."),
    programme: Optional[str] = Query(None, description="Filtre programme (token, ex. Fikra)."),
) -> Dict[str, Any]:
    """Renvoie les derniers leads ESTIA, filtrables par pôle et/ou programme."""
    client = get_client()
    domain = list(_BASE_DOMAIN)
    if pole:
        domain = domain + [["tag_ids.name", "=", pole]]
    if programme:
        domain = domain + [["tag_ids.name", "=", programme]]

    try:
        rows = client.call(
            "crm.lead", "search_read",
            [domain, [
                "contact_name", "partner_id", "phone", "email_from", "city",
                "create_date", "stage_id", "tag_ids",
            ]],
            {"limit": limite, "order": "create_date desc"},
        )

        # Résolution des noms de tags pour déduire programme + pôle de chaque lead.
        all_tag_ids = {tid for row in rows for tid in (row.get("tag_ids") or [])}
        names = _tag_name_map(client, list(all_tag_ids))
        prog_set = set(PROGRAMMES)
        pole_set = set(POLES)

        leads = []
        for row in rows:
            tag_names = [names.get(int(t), "") for t in (row.get("tag_ids") or [])]
            prog = next((t for t in tag_names if t in prog_set), None)
            pol = next((t for t in tag_names if t in pole_set), None)
            stage = row.get("stage_id")
            raw_stage = stage[1] if isinstance(stage, (list, tuple)) and len(stage) > 1 else "Nouveau lead"
            leads.append({
                "id": int(row["id"]),
                "nom": row.get("contact_name") or (row.get("partner_id") or [None, "—"])[1],
                "telephone": row.get("phone") or "—",
                "email": row.get("email_from") or "—",
                "programme": (prog or "—").replace("_", " "),
                # Token brut (avec underscores) — requis par POST /crm/stage-changed.
                "programme_token": prog or None,
                "pole": pol or "—",
                "ville": row.get("city") or "—",
                "date": (row.get("create_date") or "")[:10],
                # Étape CRM traduite en FR (Odoo peut renvoyer "New", "Won", etc.).
                "statut": STAGE_LABELS.get(raw_stage, raw_stage),
            })
        return {"leads": leads, "odoo_disponible": True}
    except OdooError as exc:
        logger.warning("[dashboard/leads] Odoo indisponible : %s", exc)
        return {"leads": [], "odoo_disponible": False, "message": str(exc)}


# =============================================================================
# 3) GET /dashboard/predictions — prévisions simples + alertes
# =============================================================================

def _empty_predictions(odoo_disponible: bool, message: Optional[str] = None) -> Dict[str, Any]:
    pred: Dict[str, Any] = {
        "prevision_semaine_prochaine": 0,
        "programme_en_hausse": None,
        "taux_conversion_prevu": 0.0,
        "tendance_mensuelle": [],
        "leads_par_semaine": [],
        "alertes": [],
        "odoo_disponible": odoo_disponible,
    }
    if message:
        pred["message"] = message
    return pred


def _count_between(client, start: datetime, end: datetime, extra: Optional[list] = None) -> int:
    """Compte les leads ESTIA créés dans [start, end), avec filtre additionnel optionnel."""
    domain = _BASE_DOMAIN + [
        ["create_date", ">=", start.strftime("%Y-%m-%d %H:%M:%S")],
        ["create_date", "<", end.strftime("%Y-%m-%d %H:%M:%S")],
    ]
    if extra:
        domain = domain + extra
    return int(client.call("crm.lead", "search_count", [domain]))


@router.get("/predictions")
def dashboard_predictions() -> Dict[str, Any]:
    """Prévisions simples basées sur l'historique récent des leads ESTIA."""
    client = get_client()
    now = datetime.now(timezone.utc)

    try:
        # Comptes hebdomadaires sur les 8 dernières semaines (du plus ancien au plus récent).
        semaines: List[Dict[str, Any]] = []
        for i in range(7, -1, -1):
            start = now - timedelta(days=7 * (i + 1))
            end = now - timedelta(days=7 * i)
            semaines.append({"semaine": f"S-{i}", "count": _count_between(client, start, end)})

        counts = [s["count"] for s in semaines]
        # Prévision = moyenne des 4 dernières semaines.
        four = counts[-4:] or [0]
        prevision = round(sum(four) / len(four))

        # Programme en plus forte croissance : 7 derniers jours vs 7 jours précédents.
        programme_en_hausse = None
        meilleure_croissance = None
        for prog in PROGRAMMES:
            recent = _count_between(client, now - timedelta(days=7), now, [["tag_ids.name", "=", prog]])
            precedent = _count_between(
                client, now - timedelta(days=14), now - timedelta(days=7), [["tag_ids.name", "=", prog]]
            )
            croissance = recent - precedent
            if recent > 0 and (meilleure_croissance is None or croissance > meilleure_croissance):
                meilleure_croissance = croissance
                programme_en_hausse = {"programme": prog.replace("_", " "), "croissance": croissance}

        # Taux de conversion (réel) — sert aussi de "prévu".
        total = int(client.call("crm.lead", "search_count", [_BASE_DOMAIN]))
        convertis = int(
            client.call("crm.lead", "search_count", [_BASE_DOMAIN + [["stage_id.name", "=", "Converti"]]])
        )
        taux = round(convertis / total, 4) if total else 0.0

        # Tendance mensuelle (réutilise le regroupement Odoo).
        tendance = []
        try:
            groups = client.call(
                "crm.lead", "read_group",
                [_BASE_DOMAIN, ["create_date"], ["create_date:month"]], {"lazy": False},
            )
            tendance = [
                {"mois": g.get("create_date:month"), "count": int(g.get("__count", 0))} for g in groups
            ]
        except OdooError:
            tendance = []

        # Alertes.
        alertes = []
        if taux < 0.20:
            alertes.append({"niveau": "rouge", "message": f"Taux de conversion faible ({round(taux * 100)} %)."})
        if len(counts) >= 3 and counts[-1] < counts[-2] < counts[-3]:
            alertes.append({"niveau": "orange", "message": "Leads en baisse sur 2 semaines consécutives."})
        if not alertes:
            alertes.append({"niveau": "vert", "message": "Tendance saine, aucun signal d'alerte."})

        return {
            "prevision_semaine_prochaine": prevision,
            "programme_en_hausse": programme_en_hausse,
            "taux_conversion_prevu": taux,
            "tendance_mensuelle": tendance,
            "leads_par_semaine": semaines,
            "alertes": alertes,
            "odoo_disponible": True,
        }
    except OdooError as exc:
        logger.warning("[dashboard/predictions] Odoo indisponible : %s", exc)
        return _empty_predictions(False, str(exc))


# =============================================================================
# 4) POST /dashboard/marketing/message — génération via l'API Claude
# =============================================================================

class MarketingRequest(BaseModel):
    """Paramètres de génération d'un message marketing ESTIA."""

    segment: str = Field(..., description="Segment cible (ex. « Femmes entrepreneurs »).")
    programme: str = Field(..., description="Programme cible (token ou libellé).")
    canal: str = Field("WhatsApp", description="Canal : WhatsApp | Email | SMS.")


# Prompt système stable (mis en cache pour réduire le coût des appels répétés).
_MARKETING_SYSTEM = (
    "Tu es ESTIA, l'assistante IA marketing de Station A Corporation (incubateur "
    "entrepreneurial marocain). Tu rédiges des messages marketing courts, chaleureux et "
    "incitatifs, en français, adaptés au canal de diffusion :\n"
    "- WhatsApp : très court, ton direct, 1 à 2 emojis maximum.\n"
    "- SMS : ultra court (≤ 160 caractères), sans emoji.\n"
    "- Email : un objet accrocheur + un corps de 2 à 3 phrases.\n"
    "Réponds UNIQUEMENT en JSON valide avec exactement les clés : "
    '"message" (le texte), "objet" (objet/accroche court), "cta" (appel à l\'action court).'
)

_MARKETING_SCHEMA = {
    "type": "object",
    "properties": {
        "message": {"type": "string"},
        "objet": {"type": "string"},
        "cta": {"type": "string"},
    },
    "required": ["message", "objet", "cta"],
    "additionalProperties": False,
}


def _fallback_marketing(req: MarketingRequest) -> Dict[str, str]:
    """Message de repli (templated) si l'API Claude est indisponible (mode démo)."""
    prog = req.programme.replace("_", " ")
    return {
        "message": (
            f"Bonjour ! Le programme {prog} de Station A est pensé pour vous "
            f"({req.segment}). ESTIA vous accompagne pas à pas — répondez pour démarrer ! 🚀"
        ),
        "objet": f"{prog} — votre prochaine opportunité avec Station A",
        "cta": "Démarrer avec ESTIA",
    }


@router.post("/marketing/message")
def marketing_message(req: MarketingRequest) -> Dict[str, Any]:
    """Génère un message marketing via l'API Claude (repli gracieux si indisponible)."""
    # Pas de clé -> mode démo (templated), sans erreur.
    if not os.getenv("ANTHROPIC_API_KEY"):
        logger.info("[marketing] ANTHROPIC_API_KEY absente -> message de repli (démo).")
        return {**_fallback_marketing(req), "source": "demo"}

    try:
        import anthropic  # import paresseux : pas requis si la clé est absente
    except ImportError:
        logger.warning("[marketing] SDK 'anthropic' non installé -> repli (pip install anthropic).")
        return {**_fallback_marketing(req), "source": "demo"}

    try:
        client = anthropic.Anthropic()  # lit ANTHROPIC_API_KEY depuis l'environnement
        user_prompt = (
            f"Segment cible : {req.segment}\n"
            f"Programme à promouvoir : {req.programme.replace('_', ' ')}\n"
            f"Canal de diffusion : {req.canal}\n"
            "Génère le message marketing."
        )
        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=1024,
            # Prompt système mis en cache (prefix stable) — voir prompt caching.
            # La sortie JSON est imposée par _MARKETING_SYSTEM (clés exactes) puis
            # validée via json.loads ci-dessous. On évite tout paramètre non
            # supporté par le SDK Messages (ex. output_config) qui ferait échouer
            # l'appel et basculer systématiquement en mode démo.
            system=[{"type": "text", "text": _MARKETING_SYSTEM, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": user_prompt}],
        )
        raw = next((b.text for b in response.content if getattr(b, "type", None) == "text"), "")
        data = json.loads(raw)
        return {
            "message": data.get("message", ""),
            "objet": data.get("objet", ""),
            "cta": data.get("cta", ""),
            "source": "claude",
        }
    except Exception as exc:  # toute erreur (réseau, clé invalide, SDK) -> repli gracieux
        logger.warning("[marketing] Appel Claude échoué -> repli : %s", exc)
        return {**_fallback_marketing(req), "source": "demo"}


# =============================================================================
# 5) POST /dashboard/marketing/send — envoi en masse (WhatsApp / Email)
# =============================================================================

class CampaignRecipient(BaseModel):
    """Destinataire d'une campagne marketing."""

    name: Optional[str] = Field(None, description="Nom du porteur.")
    telephone: Optional[str] = Field(None, description="Téléphone (WhatsApp).")
    email: Optional[str] = Field(None, description="Email.")
    language: Optional[str] = Field("fr", description="Langue (fr/ar/darija).")
    programme: Optional[str] = Field(None, description="Token de programme.")
    opted_in_whatsapp: bool = Field(False, description="Consentement WhatsApp (obligatoire Meta).")
    in_24h_window: bool = Field(False, description="True si client actif < 24h (texte libre WhatsApp).")


class CampaignMessage(BaseModel):
    """Message marketing à diffuser (sortie de /dashboard/marketing/message)."""

    message: str = Field(..., description="Corps du message.")
    objet: str = Field("Station A", description="Objet/accroche (utilisé comme sujet email).")
    cta: str = Field("", description="Appel à l'action (ajouté au corps).")


class CampaignSendRequest(BaseModel):
    """Requête d'envoi en masse d'une campagne marketing."""

    message: CampaignMessage
    recipients: List[CampaignRecipient] = Field(default_factory=list)
    canal: str = Field("whatsapp", description="Canal : whatsapp | email | both.")
    demo_mode: bool = Field(False, description="Si True, simule l'envoi sans appeler les APIs externes.")


def _per_recipient_results(
    recipients: List[CampaignRecipient],
    wa_results: Optional[List[Dict[str, Any]]] = None,
    em_results: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """Restructure des résultats par canal en un enregistrement par destinataire."""
    out = []
    for i, r in enumerate(recipients):
        out.append({
            "to":       r.telephone or r.email or "—",
            "name":     r.name     or "—",
            "whatsapp": wa_results[i] if wa_results and i < len(wa_results) else None,
            "email":    em_results[i] if em_results and i < len(em_results) else None,
        })
    return out


@router.post("/marketing/send")
def marketing_send(req: CampaignSendRequest) -> Dict[str, Any]:
    """Diffuse un message marketing en masse (WhatsApp, Email, ou les deux).

    demo_mode=True : renvoie des résultats simulés sans appeler aucune API externe.
    canal="both"   : envoie WhatsApp ET email à chaque destinataire.
    Conformité Meta : opt-in par destinataire ; hors fenêtre 24h → template fallback.
    """
    canal = (req.canal or "whatsapp").lower()
    total = len(req.recipients)

    # ── Mode démo : simulation pure ──────────────────────────────────────────
    if req.demo_mode:
        results = []
        for r in req.recipients:
            entry: Dict[str, Any] = {"to": r.telephone or r.email or "—", "name": r.name or "—"}
            entry["whatsapp"] = {
                "status": "sent", "provider": "demo",
                "detail": "Simulation mode démo", "channel": "whatsapp",
            } if canal in ("whatsapp", "both") else None
            entry["email"] = {
                "status": "sent", "provider": "demo",
                "detail": "Simulation mode démo", "channel": "email",
            } if canal in ("email", "both") else None
            results.append(entry)
        return {
            "demo_mode": True, "channel": canal,
            "total": total, "sent": total, "skipped": 0, "failed": 0, "disabled": 0,
            "results": results,
        }

    # ── Mode production ───────────────────────────────────────────────────────
    try:
        from backend.notifications import get_service

        svc = get_service()
        rec_dicts = [r.model_dump() for r in req.recipients]
        msg_dict  = req.message.model_dump()

        if canal == "both":
            wa = svc.send_campaign(rec_dicts, msg_dict, channel="whatsapp")
            em = svc.send_campaign(rec_dicts, msg_dict, channel="email")
            return {
                "demo_mode": False, "channel": canal, "total": total,
                "sent":     wa["sent"]     + em["sent"],
                "skipped":  wa["skipped"]  + em["skipped"],
                "failed":   wa["failed"]   + em["failed"],
                "disabled": wa["disabled"] + em["disabled"],
                "results":  _per_recipient_results(req.recipients, wa["results"], em["results"]),
            }

        summary = svc.send_campaign(rec_dicts, msg_dict, channel=canal)
        wa_res = summary["results"] if canal == "whatsapp" else None
        em_res = summary["results"] if canal == "email"    else None
        return {
            "demo_mode": False, "channel": canal,
            "total":    summary["total"],
            "sent":     summary["sent"],
            "skipped":  summary["skipped"],
            "failed":   summary["failed"],
            "disabled": summary["disabled"],
            "results":  _per_recipient_results(req.recipients, wa_res, em_res),
        }

    except Exception as exc:
        logger.warning("[marketing/send] envoi de campagne échoué : %s", exc)
        return {
            "demo_mode": req.demo_mode, "channel": canal, "total": total,
            "sent": 0, "skipped": 0, "failed": 0, "disabled": total,
            "results": _per_recipient_results(req.recipients),
            "message": str(exc),
        }
