"""API FastAPI exposant le chatbot RAG de Station A."""
from __future__ import annotations

import json
import logging
import os
import re
import unicodedata
import uuid
from typing import List, Literal, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field, ValidationError

from rag.chain import answer, get_llm
from rag.recommendation import infer_programme, programme_label, recommendation_reason

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("stationa.api")

app = FastAPI(title="Station A — Chatbot RAG", version="1.2.0")

# CORS — origines autorisées lues depuis CORS_ORIGINS (liste séparée par des
# virgules). Défaut dev : le serveur Vite local. En prod, on renseigne le
# domaine du frontend déployé dans .env.
_cors_origins = [
    o.strip() for o in (os.getenv("CORS_ORIGINS") or "http://localhost:5173").split(",") if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routeur dashboard
try:
    from api.routes.odoo_dashboard import router as dashboard_router
    app.include_router(dashboard_router)
except Exception:
    logger.exception("Routeur dashboard non monté")

# --- Historique sessions ---
_SESSIONS: dict[str, List[dict]] = {}
_HISTORY_MAX = 20

def _get_history(session_id: str) -> List[dict]:
    return _SESSIONS.get(session_id, [])

def _append_history(session_id: str, role: str, content: str) -> None:
    if not content:
        return
    convo = _SESSIONS.setdefault(session_id, [])
    convo.append({"role": role, "content": content})
    if len(convo) > _HISTORY_MAX:
        del convo[:len(convo) - _HISTORY_MAX]

# --- Détection langue ---
_ARABIC_RE = re.compile(r"[؀-ۿ]")
_DARIJA_AR_MARKERS = ("واش", "بغيت", "بغينا", "شنو", "فين", "دابا", "بزاف", "خدمة", "فلوس", "كاين", "علاش", "شحال", "ديال", "مزيان", "واخا", "كيفاش", "بحال")
# NB : on évite les marqueurs qui collisionnent avec des mots français courants.
# « fin » a été retiré (« à la fin », « fin de projet », « enfin ») car il
# déclenchait des faux positifs darija sur des phrases françaises.
# « kain » retiré (« kain un probleme » est du français courant) — on garde
# « kayn », moins ambigu. « labas » retiré car il apparaît dans des phrases
# françaises/anglaises et déclenchait aussi des faux positifs.
_DARIJA_LATIN_MARKERS = {"bghit", "bgit", "bghyt", "bghina", "chno", "chhal", "ch7al", "wach", "wash", "bzaf", "bzzaf", "bezzaf", "khdma", "khedma", "flous", "drari", "smiti", "kayn", "kifash", "kifach", "afak", "wakha", "wa5a", "dyal", "mzyan", "mezian", "khoya", "sahbi", "zwin", "3afak", "fhad", "chwiya", "mamzyanch"}

def detect_language(text: str) -> str:
    if not text:
        return "fr"
    if _ARABIC_RE.search(text):
        return "darija" if any(m in text for m in _DARIJA_AR_MARKERS) else "ar"
    words = set(re.findall(r"[a-z0-9]+", text.lower()))
    return "darija" if words & _DARIJA_LATIN_MARKERS else "fr"

# --- Schémas Pydantic ---
class ChatRequest(BaseModel):
    # NB : l'historique de conversation n'est PAS transmis par le client. Il est
    # persisté côté serveur, par session, dans _SESSIONS (cf. _get_history /
    # _append_history) et réinjecté automatiquement dans le pipeline RAG. Le
    # client n'a donc qu'à renvoyer le même session_id d'un message à l'autre.
    message: Optional[str] = None
    question: Optional[str] = None
    session_id: Optional[str] = None
    language: Optional[str] = None
    def get_text(self) -> str:
        return (self.question or self.message or "").strip()

class SourceDetail(BaseModel):
    source: Optional[str] = None
    title: Optional[str] = None
    category: Optional[str] = None
    score: float

class ChatResponse(BaseModel):
    answer: str
    reply: str
    sources: List[str] = []
    sources_detailed: List[SourceDetail] = []
    session_id: str
    language: str

class Lead(BaseModel):
    name: str
    telephone: Optional[str] = None
    ville: Optional[str] = None
    secteur: Optional[str] = None
    message: Optional[str] = None
    source: Optional[str] = None
    programme: Optional[str] = None
    email: Optional[str] = None
    language: Optional[str] = None
    opted_in_whatsapp: bool = False

class LeadResponse(BaseModel):
    id: str
    status: str = "received"
    odoo_lead_id: Optional[int] = None
    odoo_status: str = "received"
    notifications: Optional[dict] = None

class ProfileMessage(BaseModel):
    role: str
    content: str

class ProfileRequest(BaseModel):
    messages: List[ProfileMessage]
    session_id: str

class ProfileResponse(BaseModel):
    session_id: str
    profil: Optional[Literal["novice", "structure", "operationnel"]] = None
    secteur: Optional[Literal["agriculture", "textile", "tech", "artisanat", "commerce", "autre"]] = None
    besoin: Optional[Literal["financement", "formation", "accompagnement", "marché"]] = None
    ville: Optional[str] = None
    email: Optional[str] = None
    programme_recommande: Optional[Literal["Lalla_Home", "CraftPreneur", "BoostJob", "Robotika", "Digipreneur", "INDH", "INDH_Khemisset", "Fundpreneur_INDH", "Fikra", "Tamwil", "Wajed", "CFYE", "Twiza_Market", "Banque_projets"]] = None
    raison: str = ""
    confiance: float = 0.0

# Prompt pour extraire les autres champs (sans programme)
PROFILE_SYSTEM_PROMPT = """Tu es ESTIA, l'assistante IA de Station A Corporation.
Analyse cette conversation et extrais le profil de l'entrepreneur.
Ne te préoccupe PAS du programme recommandé (il sera déterminé par d'autres règles).
Réponds UNIQUEMENT en JSON valide.

Schéma JSON attendu :
{
  "profil": "novice" | "structure" | "operationnel" | null,
  "secteur": "agriculture" | "textile" | "tech" | "artisanat" | "commerce" | "autre" | null,
  "besoin": "financement" | "formation" | "accompagnement" | "marché" | null,
  "ville": "<nom de ville ou null>",
  "email": "<email ou null>",
  "raison": "<explication courte sur le profil>",
  "confiance": <0.0 à 1.0>
}
"""

def _parse_json_object(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(cleaned[start:end+1])
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass
    raise ValueError("Réponse du modèle non parsable en JSON.")

# Normalisation
_PROGRAMMES = {"Lalla_Home", "CraftPreneur", "BoostJob", "Robotika", "Digipreneur", "INDH", "INDH_Khemisset", "Fundpreneur_INDH", "Fikra", "Tamwil", "Wajed", "CFYE", "Twiza_Market", "Banque_projets"}
_PROGRAMME_ALIASES = {"lalla home": "Lalla_Home", "craftpreneur": "CraftPreneur", "twiza market": "Twiza_Market", "twiza": "Twiza_Market", "marketplace solidaire": "Twiza_Market", "cooperative": "Twiza_Market", "coopérative": "Twiza_Market", "ecosysteme solidaire": "Twiza_Market", "banque projets": "Banque_projets", "banque de projets": "Banque_projets", "projet cle en main": "Banque_projets"}

def _normalize_programme(value: object) -> Optional[str]:
    if not isinstance(value, str):
        return None
    raw = value.strip()
    if raw in _PROGRAMMES:
        return raw
    key = re.sub(r"\s+", " ", raw.lower().replace("-", " ").replace("_", " ")).strip()
    return _PROGRAMME_ALIASES.get(key)

_SECTEURS = {"agriculture", "textile", "tech", "artisanat", "commerce", "autre"}
_SECTEUR_ALIASES = {"robotique": "tech", "artisanat": "artisanat", "artisan": "artisanat", "cooperative": "artisanat", "coopérative": "artisanat"}
_BESOINS = {"financement", "formation", "accompagnement", "marché"}
_BESOIN_ALIASES = {"vitrine en ligne": "marché", "marketplace": "marché", "vente": "marché"}

def _normalize_secteur(value: object) -> Optional[str]:
    if not isinstance(value, str):
        return None
    low = value.lower().strip()
    if low in _SECTEURS:
        return low
    return _SECTEUR_ALIASES.get(low)

def _normalize_besoin(value: object) -> Optional[str]:
    if not isinstance(value, str):
        return None
    low = value.lower().strip()
    if low in _BESOINS:
        return low
    return _BESOIN_ALIASES.get(low)

# --- Endpoints ---
@app.get("/health")
def health() -> dict:
    return {"status": "ok"}

@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    text = request.get_text()
    if not text:
        raise HTTPException(422, "message requis")
    session_id = request.session_id or str(uuid.uuid4())
    language = request.language or detect_language(text)
    tagged_text = f"[LANGUE: {language}] {text}"
    history = _get_history(session_id)
    try:
        result = answer(tagged_text, language=language, history=history)
    except Exception:
        # On loggue la trace complète côté serveur mais on ne renvoie qu'un
        # message générique au client (ne pas exposer le détail de l'exception).
        logger.exception("Erreur pipeline RAG dans /chat")
        raise HTTPException(500, "Erreur interne, réessayez plus tard")
    detailed = result.get("sources", [])
    _append_history(session_id, "user", text)
    _append_history(session_id, "bot", result["answer"])
    filenames = list({item.get("source") for item in detailed if item.get("source")})
    return ChatResponse(
        answer=result["answer"],
        reply=result["answer"],
        sources=filenames,
        sources_detailed=[SourceDetail(**item) for item in detailed],
        session_id=session_id,
        language=language,
    )

@app.post("/lead", response_model=LeadResponse, status_code=201)
def create_lead(lead: Lead) -> LeadResponse:
    lead_id = str(uuid.uuid4())
    logger.info("Lead reçu: %s", lead.model_dump())
    programme = _normalize_programme(lead.programme)
    odoo_lead_id = None
    odoo_status = "odoo_unavailable"
    try:
        from backend.odoo.crm import sync_lead
        result = sync_lead(lead.model_dump(), programme=programme)
        odoo_lead_id = result.get("lead_id")
        odoo_status = "synced"
    except Exception as e:
        logger.warning("Odoo sync failed: %s", e)
    notifications = None
    try:
        from backend.notifications import get_service
        lang = lead.language or detect_language(lead.message or lead.name or "")
        notifications = get_service().notify_lead_created(
            {"name": lead.name, "telephone": lead.telephone, "email": lead.email, "language": lang, "lead_id": lead_id},
            programme=programme,
            opted_in_whatsapp=lead.opted_in_whatsapp,
        )
    except Exception as e:
        logger.warning("Notifications failed: %s", e)
    return LeadResponse(id=lead_id, odoo_lead_id=odoo_lead_id, odoo_status=odoo_status, notifications=notifications)

class StageChangedRequest(BaseModel):
    name: str
    telephone: Optional[str] = None
    email: Optional[str] = None
    language: Optional[str] = None
    programme: Optional[str] = None
    old_stage: str
    new_stage: str
    opted_in_whatsapp: bool = False
    odoo_lead_id: Optional[int] = None

_QUALIFIED_STAGES = frozenset({"qualifie", "qualified", "qualifie par estia", "preselectionne", "preselectionnee"})

def _norm_stage(stage: str) -> str:
    decomposed = unicodedata.normalize("NFD", (stage or "").lower())
    return "".join(c for c in decomposed if unicodedata.category(c) != "Mn").strip()

# ⚠️ NOTE : Cet endpoint est conservé pour usage external (webhooks Odoo futurs).
# Le dashboard frontend utilise maintenant POST /dashboard/leads/stage (qui persiste
# dans Odoo + déclenche les notifications). Ne pas supprimer ce endpoint.
@app.post("/crm/stage-changed")
def crm_stage_changed(request: StageChangedRequest) -> dict:
    try:
        from backend.notifications import get_service
        lang = request.language or "fr"
        lead_data = {"name": request.name, "telephone": request.telephone, "email": request.email, "language": lang}
        svc = get_service()
        stage_norm = _norm_stage(request.new_stage)
        if stage_norm in _QUALIFIED_STAGES:
            notifs = svc.notify_lead_qualified(
                lead_data, request.programme, opted_in_whatsapp=request.opted_in_whatsapp
            )
            trigger = "lead_qualified"
        else:
            notifs = svc.notify_stage_changed(
                lead_data, request.old_stage, request.new_stage,
                programme=request.programme, opted_in_whatsapp=request.opted_in_whatsapp,
            )
            trigger = "stage_changed"
        return {"status": "processed", "trigger": trigger, "notifications": notifs}
    except Exception:
        # Trace complète côté serveur, message générique au client : on
        # n'expose jamais le détail de l'exception (str(e)).
        logger.exception("Erreur dans /crm/stage-changed")
        return {"status": "error", "detail": "Erreur interne, réessayez plus tard"}

@app.post("/profile", response_model=ProfileResponse)
def profile(request: ProfileRequest) -> ProfileResponse:
    if not request.messages:
        raise HTTPException(422, "messages requis")
    # 1. Règles déterministes pour le programme
    user_messages = [m.content for m in request.messages if m.role.lower() in ("user", "human")]
    user_convo = "\n".join(user_messages)
    rule_programme = infer_programme(user_convo)
    logger.info(f"[profile] Règle métier -> programme = {rule_programme}")
    # 2. Appel LLM pour les autres champs
    convo = "\n".join(f"{m.role}: {m.content}" for m in request.messages[-12:])
    try:
        llm = get_llm().bind(response_format={"type": "json_object"})
        response = llm.invoke([SystemMessage(content=PROFILE_SYSTEM_PROMPT), HumanMessage(content=f"Conversation :\n{convo}")])
        raw = response.content if isinstance(response.content, str) else str(response.content)
        data = _parse_json_object(raw)
    except Exception:
        # On loggue la trace complète côté serveur mais on ne renvoie qu'un
        # message générique au client (ne pas exposer le détail de l'exception).
        logger.exception("Erreur analyse du profil dans /profile")
        raise HTTPException(500, "Erreur lors de l'analyse du profil, réessayez plus tard")
    # 3. Construire la réponse
    besoin_val = _normalize_besoin(data.get("besoin"))
    email_val = data.get("email")
    if email_val and isinstance(email_val, str):
        email_val = email_val.strip() or None
    if rule_programme:
        programme = rule_programme
        confiance = 0.9
        raison = recommendation_reason(rule_programme)
        # Ajouter éventuellement la raison du LLM
        llm_raison = data.get("raison", "")
        if llm_raison and llm_raison not in raison:
            raison = f"{raison} {llm_raison}"
    else:
        programme = None
        confiance = 0.3
        raison = data.get("raison", "")
    return ProfileResponse(
        session_id=request.session_id,
        profil=data.get("profil"),
        secteur=_normalize_secteur(data.get("secteur")),
        besoin=besoin_val,
        ville=data.get("ville"),
        email=email_val,
        programme_recommande=programme,
        raison=raison[:200],
        confiance=confiance,
    )


# =============================================================================
# Webhook WhatsApp entrant — réponse automatique via le pipeline RAG
# =============================================================================
# Permet à ESTIA de répondre AUTOMATIQUEMENT aux messages WhatsApp reçus, sans
# intervention humaine. L'utilisateur ayant écrit le premier, on est dans la
# fenêtre 24h de Meta : on peut donc renvoyer du texte libre (pas de template).
#
# Configuration Meta (Developers > WhatsApp > Configuration > Webhook) :
#   Callback URL : https://<votre-domaine>/webhook/whatsapp
#   Verify token : valeur de WHATSAPP_VERIFY_TOKEN

# Petits messages de repli (par langue) si le pipeline RAG est indisponible.
_WEBHOOK_FALLBACK = {
    "fr": "Bonjour 👋 Je suis ESTIA, l'assistante de Station A. Je reviens vers vous très vite !",
    "ar": "مرحبا 👋 أنا ESTIA، مساعدة Station A. سأعود إليك قريبا!",
    "darija": "السلام 👋 أنا ESTIA ديال Station A. غادي نرجع ليك دغيا!",
}


@app.get("/webhook/whatsapp")
def whatsapp_webhook_verify(request: Request):
    """Vérification du webhook par Meta (handshake GET).

    Meta envoie ``hub.mode=subscribe``, ``hub.verify_token`` et ``hub.challenge``.
    On renvoie le challenge en clair (HTTP 200) si le token correspond à
    ``WHATSAPP_VERIFY_TOKEN``, sinon HTTP 403.
    """
    import os

    params = request.query_params
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge", "")
    expected = os.getenv("WHATSAPP_VERIFY_TOKEN") or ""

    if mode == "subscribe" and expected and token == expected:
        logger.info("[webhook/whatsapp] vérification réussie")
        return PlainTextResponse(content=challenge, status_code=200)

    logger.warning("[webhook/whatsapp] vérification refusée (token invalide)")
    return PlainTextResponse(content="forbidden", status_code=403)


def _extract_whatsapp_message(payload: dict) -> tuple[Optional[str], Optional[str]]:
    """Extrait ``(sender, text)`` du payload entrant Meta.

    Structure : ``entry[].changes[].value.messages[]`` avec ``from`` et
    ``text.body`` (type ``text``). Renvoie ``(None, None)`` pour les events
    sans message texte (statuts de livraison, accusés de lecture, etc.).
    """
    try:
        for entry in payload.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                for msg in value.get("messages", []):
                    if msg.get("type") != "text":
                        continue
                    sender = msg.get("from")
                    body = (msg.get("text") or {}).get("body")
                    if sender and body:
                        return sender, body
    except (AttributeError, TypeError):
        pass
    return None, None


@app.post("/webhook/whatsapp")
async def whatsapp_webhook_incoming(request: Request) -> dict:
    """Reçoit un message WhatsApp et répond automatiquement via le RAG.

    Renvoie toujours ``{"status": "ok"}`` (HTTP 200) pour éviter que Meta ne
    re-livre l'événement en boucle — toute erreur interne est capturée.
    """
    import os

    # Vérification optionnelle du token (si fourni en query, ex. ?token=...).
    expected = os.getenv("WHATSAPP_VERIFY_TOKEN") or ""
    provided = request.query_params.get("token")
    if expected and provided is not None and provided != expected:
        logger.warning("[webhook/whatsapp] POST rejeté (token invalide)")
        return {"status": "forbidden"}

    try:
        payload = await request.json()
    except Exception:
        return {"status": "ok"}

    sender, incoming = _extract_whatsapp_message(payload)
    if not sender or not incoming:
        # Event sans message texte (statut, accusé…) — rien à faire.
        return {"status": "ok"}

    language = detect_language(incoming)
    logger.info("[webhook/whatsapp] message de %s (langue=%s)", sender, language)

    # 1. Génère la réponse via le pipeline RAG (repli gracieux si indisponible).
    try:
        result = answer(f"[LANGUE: {language}] {incoming}", language=language, history=[])
        reply_text = result.get("answer") or _WEBHOOK_FALLBACK.get(language, _WEBHOOK_FALLBACK["fr"])
    except Exception as exc:
        logger.warning("[webhook/whatsapp] RAG indisponible : %s", exc)
        reply_text = _WEBHOOK_FALLBACK.get(language, _WEBHOOK_FALLBACK["fr"])

    # 2. Renvoie la réponse en texte libre (fenêtre 24h : opted_in + in_24h_window).
    try:
        from backend.notifications import get_service
        from backend.notifications.base import NotificationMessage

        svc = get_service()
        msg = NotificationMessage(
            to=sender,
            language=language,
            text=reply_text,
            in_24h_window=True,   # l'utilisateur a initié la conversation
            opted_in=True,        # consentement implicite (il nous a écrit)
            metadata={"trigger": "webhook_reply"},
        )
        res = svc._safe_send(svc.whatsapp, msg)
        logger.info("[webhook/whatsapp] réponse %s -> %s", sender, res.status.value)
    except Exception as exc:
        logger.warning("[webhook/whatsapp] envoi de la réponse échoué : %s", exc)

    return {"status": "ok"}