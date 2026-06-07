"""API FastAPI exposant le chatbot RAG de Station A.

Endpoints :
    GET  /health   -> état du service
    POST /chat     -> question -> réponse (multilingue) + sources
    POST /lead     -> capture d'un prospect
    POST /profile  -> analyse d'une conversation -> profil entrepreneur

Caractéristiques :
    - Multilingue : détecte FR / arabe / darija et répond dans la même langue.
    - CORS activé pour le frontend.
    - Compatibilité frontend : accepte ``message`` (et ``question``) ; renvoie
      ``reply`` (alias de ``answer``), ``sources`` (noms de fichiers) et
      ``session_id``. Les sources détaillées (avec score) sont aussi exposées
      via ``sources_detailed``.

Lancement :
    uvicorn api.main:app --reload
"""
from __future__ import annotations

import json
import logging
import re
import uuid
from typing import List, Literal, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field, ValidationError

from rag.chain import answer, get_llm

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("stationa.api")

app = FastAPI(
    title="Station A — Chatbot RAG",
    description="Assistant entrepreneurial basé sur la base de connaissances Station A.",
    version="1.1.0",
)

# CORS : ouvert pour le développement du frontend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routeur dashboard Odoo — monté défensivement pour ne jamais bloquer le démarrage.
try:
    from api.routes.odoo_dashboard import router as dashboard_router

    app.include_router(dashboard_router)
except Exception:  # pragma: no cover - filet de sécurité au démarrage
    logger.exception("Routeur dashboard Odoo non monté")

# --- Détection de langue -----------------------------------------------------

_ARABIC_RE = re.compile(r"[؀-ۿ]")

# Marqueurs de darija en graphie arabe.
_DARIJA_AR_MARKERS = (
    "واش", "بغيت", "بغينا", "شنو", "فين", "دابا", "بزاف", "خدمة",
    "فلوس", "كاين", "علاش", "شحال", "ديال", "مزيان", "واخا", "كيفاش", "بحال",
)

# Marqueurs de darija en graphie latine (arabizi).
_DARIJA_LATIN_MARKERS = {
    "bghit", "bgit", "bghyt", "bghina", "chno", "chhal", "ch7al", "wach", "wash",
    "labas", "bzaf", "bzzaf", "bezzaf", "khdma", "khedma", "flous", "drari",
    "smiti", "kayn", "kain", "kifash", "kifach", "afak", "wakha", "wa5a", "daba",
    "dyal", "mzyan", "mezian", "walo", "khoya", "sahbi", "zwin", "fin", "3afak",
    "3la", "fhad", "hna", "chwiya", "mamzyanch",
}


def detect_language(text: str) -> str:
    """Détecte la langue d'une question : "fr", "ar" ou "darija".

    Heuristique :
        - Graphie arabe + marqueur darija -> "darija", sinon "ar".
        - Graphie latine + marqueur darija (arabizi) -> "darija".
        - Sinon -> "fr".

    La détection sert surtout à localiser le message de repli ; Claude
    s'aligne de toute façon sur la langue de la question.
    """
    if not text:
        return "fr"

    if _ARABIC_RE.search(text):
        if any(marker in text for marker in _DARIJA_AR_MARKERS):
            return "darija"
        return "ar"

    words = set(re.findall(r"[a-z0-9]+", text.lower()))
    if words & _DARIJA_LATIN_MARKERS:
        return "darija"
    return "fr"


# --- Schémas -----------------------------------------------------------------


class ChatRequest(BaseModel):
    """Corps de requête du endpoint /chat.

    Le frontend envoie ``message`` ; ``question`` est accepté comme alias.
    """

    message: Optional[str] = Field(None, description="Message de l'utilisateur.")
    question: Optional[str] = Field(None, description="Alias de 'message'.")
    session_id: Optional[str] = Field(None, description="Identifiant de session.")
    history: Optional[List[str]] = Field(None, description="Historique (optionnel).")
    language: Optional[str] = Field(
        None, description="Forcer la langue (fr/ar/darija) ; sinon auto-détection."
    )

    def get_text(self) -> str:
        """Retourne le texte de la question (priorité à 'question')."""
        return (self.question or self.message or "").strip()


class SourceDetail(BaseModel):
    """Source détaillée ayant servi à construire la réponse."""

    source: Optional[str] = Field(None, description="Nom du fichier source.")
    title: Optional[str] = Field(None, description="Titre du document.")
    category: Optional[str] = Field(None, description="Catégorie de la base.")
    score: float = Field(..., description="Score de similarité (0 à 1).")


class ChatResponse(BaseModel):
    """Réponse renvoyée par le endpoint /chat."""

    answer: str = Field(..., description="Réponse générée.")
    reply: str = Field(..., description="Alias de 'answer' (compatibilité frontend).")
    sources: List[str] = Field(
        default_factory=list, description="Noms de fichiers des sources (compat frontend)."
    )
    sources_detailed: List[SourceDetail] = Field(
        default_factory=list, description="Sources avec titre, catégorie et score."
    )
    session_id: str = Field(..., description="Identifiant de session.")
    language: str = Field(..., description="Langue détectée/utilisée.")


class Lead(BaseModel):
    """Prospect capturé via le formulaire."""

    name: str
    telephone: str
    ville: Optional[str] = None
    secteur: Optional[str] = None
    message: Optional[str] = None
    source: Optional[str] = None
    programme: Optional[str] = Field(
        None, description="Token de programme (sinon extrait du message 'Programme souhaité : …')."
    )
    # --- Champs notifications (optionnels, rétro-compatibles) ---
    email: Optional[str] = Field(None, description="Email du porteur (pour la confirmation email).")
    language: Optional[str] = Field(
        None, description="Langue de notification (fr/ar/darija) ; sinon détectée depuis le message."
    )
    opted_in_whatsapp: bool = Field(
        False, description="Consentement WhatsApp explicite du porteur (obligatoire pour Meta)."
    )


class LeadResponse(BaseModel):
    """Réponse à la création d'un prospect."""

    id: str
    status: str = "received"
    odoo_lead_id: Optional[int] = None
    odoo_status: str = "received"
    notifications: Optional[dict] = Field(
        None, description="Résultats des notifications WhatsApp/Email (best-effort)."
    )


class ProfileMessage(BaseModel):
    """Un message de la conversation à analyser."""

    role: str = Field(..., description="Rôle : 'user' ou 'assistant'.")
    content: str = Field(..., description="Contenu du message.")


class ProfileRequest(BaseModel):
    """Corps de requête du endpoint /profile."""

    messages: List[ProfileMessage] = Field(
        default_factory=list, description="Historique de conversation (jusqu'à 5 derniers messages analysés)."
    )
    session_id: str = Field(..., description="Identifiant de session.")


class ProfileResponse(BaseModel):
    """Profil entrepreneur extrait de la conversation."""

    session_id: str
    profil: Optional[Literal["novice", "structure", "operationnel"]] = None
    secteur: Optional[
        Literal["agriculture", "textile", "tech", "artisanat", "commerce", "autre"]
    ] = None
    besoin: Optional[Literal["financement", "formation", "accompagnement", "marché"]] = None
    ville: Optional[str] = None
    programme_recommande: Optional[
        Literal[
            "Lalla_Home",
            "CraftPreneur",
            "BoostJob",
            "Robotika",
            "Digipreneur",
            "INDH",
            "INDH_Khemisset",
            "Fundpreneur_INDH",
            "Fikra",
            "Tamwil",
            "Wajed",
            "CFYE",
        ]
    ] = None
    raison: str = Field("", description="Explication courte en français.")
    confiance: float = Field(0.0, ge=0.0, le=1.0, description="Confiance de l'analyse (0 à 1).")


# Prompt système d'extraction de profil (réponse JSON stricte).
PROFILE_SYSTEM_PROMPT = """Tu es ESTIA, l'assistante IA de Station A Corporation.
Analyse cette conversation et extrais le profil
de l'entrepreneur pour recommander le bon programme.

Programmes disponibles :
- Lalla Home : femmes, autonomie économique, artisanat/métier
- CraftPreneur : artisans, coopératives, produits artisanaux
- BoostJob : chercheurs d'emploi, insertion professionnelle
- Robotika : tech, robotique, formation, programmation
- Digipreneur : e-commerce, digital, vente en ligne
- INDH : porteurs de projets 18-40 ans, région Khémisset
- Fundpreneur INDH : financement INDH, dossier de financement
- Fikra : porteurs d'idées non encore concrétisées
- Tamwil : projet structuré cherchant financement
- Wajed : entreprise existante cherchant croissance

PRIORITÉ ABSOLUE des règles (dans cet ordre) :
1. Si genre=femme ET besoin=formation ET secteur artisanat/métier → Lalla_Home
2. Si genre=femme ET besoin=autonomie économique → Lalla_Home
3. Si secteur=artisanat ET besoin=digitalisation → CraftPreneur
4. Si besoin=emploi/insertion → BoostJob
5. Si secteur=robotique/tech → Robotika
6. Si besoin=e-commerce → Digipreneur
7. Si ville=Khémisset ET age 18-40 → INDH_Khemisset
8. Si besoin=financement INDH → Fundpreneur_INDH
9. Si novice + idée non concrétisée → Fikra
10. Si projet structuré + financement → Tamwil
11. Si entreprise existante → Wajed

IMPORTANT : Une femme débutante cherchant
une formation métier → Lalla_Home, PAS Fikra.

Réponds UNIQUEMENT en JSON valide.

Schéma JSON attendu (utilise exactement ces clés et uniquement ces valeurs autorisées) :
{
  "profil": "novice" | "structure" | "operationnel" | null,
  "secteur": "agriculture" | "textile" | "tech" | "artisanat" | "commerce" | "autre" | null,
  "besoin": "financement" | "formation" | "accompagnement" | "marché" | null,
  "ville": "<nom de ville ou null>",
  "programme_recommande": "Lalla_Home" | "CraftPreneur" | "BoostJob" | "Robotika" | "Digipreneur" | "INDH" | "INDH_Khemisset" | "Fundpreneur_INDH" | "Fikra" | "Tamwil" | "Wajed" | "CFYE" | null,
  "raison": "<explication courte en français>",
  "confiance": <nombre entre 0.0 et 1.0>
}
Pour "programme_recommande", utilise EXACTEMENT l'un de ces identifiants, avec underscore (ex. "Lalla_Home", "Fundpreneur_INDH").
Si les informations sont insuffisantes, mets "confiance" en dessous de 0.5 et "programme_recommande": null."""


def _parse_json_object(text: str) -> dict:
    """Extrait un objet JSON depuis la réponse du modèle.

    Tolère d'éventuelles barrières Markdown (```json ... ```) et du texte
    parasite autour de l'objet.

    Raises:
        ValueError: si aucun JSON valide ne peut être extrait.
    """
    cleaned = text.strip()
    if cleaned.startswith("```"):
        # Retire la barrière ```json ... ``` éventuelle.
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    # Repli : isole le premier objet {...}.
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start != -1 and end > start:
        try:
            return json.loads(cleaned[start : end + 1])
        except json.JSONDecodeError:
            pass
    raise ValueError("Réponse du modèle non parsable en JSON.")


# Tokens canoniques de l'enum programme_recommande (doivent coller au Literal).
_PROGRAMMES = {
    "Lalla_Home", "CraftPreneur", "BoostJob", "Robotika", "Digipreneur",
    "INDH", "INDH_Khemisset", "Fundpreneur_INDH", "Fikra", "Tamwil", "Wajed", "CFYE",
}

# Alias (forme normalisée minuscule, espaces) -> token canonique.
# Le modèle écrit souvent les noms avec espaces ("Lalla Home") : on les ramène
# au token attendu par le schéma Pydantic pour éviter un 422.
_PROGRAMME_ALIASES = {
    "lalla home": "Lalla_Home",
    "craftpreneur": "CraftPreneur",
    "craft preneur": "CraftPreneur",
    "boostjob": "BoostJob",
    "boost job": "BoostJob",
    "robotika": "Robotika",
    "digipreneur": "Digipreneur",
    "indh": "INDH",
    "indh khemisset": "INDH_Khemisset",
    "indh_khemisset": "INDH_Khemisset",
    "indh mohammedia": "INDH",
    "fundpreneur indh": "Fundpreneur_INDH",
    "fundpreneur": "Fundpreneur_INDH",
    "fikra": "Fikra",
    "tamwil": "Tamwil",
    "wajed": "Wajed",
    "cfye": "CFYE",
}


def _normalize_programme(value: object) -> Optional[str]:
    """Ramène une valeur de programme au token canonique de l'enum, sinon None.

    Tolère les variations de casse, d'espaces, de tirets/underscores et les
    noms en toutes lettres renvoyés par le LLM (ex. "Lalla Home" -> "Lalla_Home").
    """
    if not isinstance(value, str):
        return None
    raw = value.strip()
    if raw in _PROGRAMMES:
        return raw
    key = re.sub(r"\s+", " ", raw.lower().replace("-", " ").replace("_", " ")).strip()
    return _PROGRAMME_ALIASES.get(key)


def _programme_from_message(message: Optional[str]) -> Optional[str]:
    """Extrait le programme d'un message « Programme souhaité : X » et le normalise.

    Le frontend insère cette ligne dans le message du lead ; on en déduit le token.
    """
    if not message:
        return None
    match = re.search(r"Programme souhait[ée]\s*:\s*(.+)", message)
    if not match:
        return None
    return _normalize_programme(match.group(1).splitlines()[0].strip())


# --- Endpoints ---------------------------------------------------------------


@app.get("/health")
def health() -> dict:
    """Vérifie que l'API est opérationnelle."""
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    """Répond à une question (multilingue) et renvoie les sources utilisées."""
    text = request.get_text()
    if not text:
        raise HTTPException(status_code=422, detail="Le champ 'message' (ou 'question') est requis.")

    session_id = request.session_id or str(uuid.uuid4())
    language = request.language or detect_language(text)

    try:
        result = answer(text, language=language)
    except FileNotFoundError as exc:
        # Vector store absente : il faut lancer l'ingestion.
        logger.error("Vector store manquante : %s", exc)
        raise HTTPException(status_code=503, detail=str(exc))
    except EnvironmentError as exc:
        # Clé API manquante.
        logger.error("Configuration manquante : %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception:  # pragma: no cover - filet de sécurité
        logger.exception("Erreur inattendue lors du traitement de la requête")
        raise HTTPException(status_code=500, detail="Erreur interne du serveur.")

    detailed = result.get("sources", [])

    # Liste de noms de fichiers uniques (le frontend fait sources.join(", ")).
    filenames: List[str] = []
    for item in detailed:
        name = item.get("source")
        if name and name not in filenames:
            filenames.append(name)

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
    """Enregistre un prospect (capture de lead) et le pousse vers Odoo CRM.

    La synchronisation Odoo est *best-effort* : si Odoo est indisponible, on logue
    l'erreur et on renvoie tout de même le lead (aucun blocage côté utilisateur).
    """
    lead_id = str(uuid.uuid4())
    logger.info("[lead] %s id=%s", lead.model_dump(), lead_id)

    # Programme : champ direct si fourni, sinon extrait du message du formulaire.
    programme = _normalize_programme(lead.programme) or _programme_from_message(lead.message)

    # Push Odoo (dégradation gracieuse : import paresseux + capture large).
    odoo_lead_id: Optional[int] = None
    odoo_status = "odoo_unavailable"
    try:
        from backend.odoo.crm import sync_lead

        result = sync_lead(lead.model_dump(), programme=programme)
        odoo_lead_id = result.get("lead_id")
        odoo_status = "synced"
        logger.info(
            "[lead->odoo] crm.lead id=%s pôle=%s programme=%s",
            odoo_lead_id, result.get("pole"), programme,
        )
    except Exception as exc:  # OdooError ou tout imprévu : ne jamais bloquer le lead.
        logger.warning("[lead->odoo] Odoo indisponible, lead conservé localement : %s", exc)

    # Notifications (WhatsApp + Email) — best-effort, jamais bloquant.
    # La langue est déduite du formulaire, sinon du message saisi.
    notifications: Optional[dict] = None
    try:
        from backend.notifications import get_service

        language = lead.language or detect_language(lead.message or lead.name or "")
        notifications = get_service().notify_lead_created(
            {
                "name": lead.name,
                "telephone": lead.telephone,
                "email": lead.email,
                "language": language,
            },
            programme=programme,
            opted_in_whatsapp=lead.opted_in_whatsapp,
        )
    except Exception as exc:  # filet ultime : aucune notif ne doit casser /lead.
        logger.warning("[lead->notif] notifications non envoyées : %s", exc)

    return LeadResponse(
        id=lead_id,
        status="received",
        odoo_lead_id=odoo_lead_id,
        odoo_status=odoo_status,
        notifications=notifications,
    )


class StageChangedRequest(BaseModel):
    """Notification d'un changement d'étape CRM (hook appelable par Odoo/automation)."""

    name: str = Field(..., description="Nom du porteur.")
    telephone: Optional[str] = Field(None, description="Téléphone (pour WhatsApp).")
    email: Optional[str] = Field(None, description="Email (pour la notification email).")
    language: Optional[str] = Field(None, description="Langue (fr/ar/darija) ; sinon 'fr'.")
    programme: Optional[str] = Field(None, description="Token de programme (ex. Lalla_Home).")
    old_stage: str = Field(..., description="Étape précédente (ex. « Qualifié par ESTIA »).")
    new_stage: str = Field(..., description="Nouvelle étape (ex. « Inscrit au programme »).")
    opted_in_whatsapp: bool = Field(False, description="Consentement WhatsApp du porteur.")
    odoo_lead_id: Optional[int] = Field(None, description="Id du lead Odoo (traçabilité).")


@app.post("/crm/stage-changed")
def crm_stage_changed(request: StageChangedRequest) -> dict:
    """Déclenche une notification transactionnelle lors d'un changement d'étape CRM.

    Hook best-effort : appelable depuis une automation Odoo (action serveur /
    webhook) ou manuellement. Ne lève jamais — renvoie le détail des envois.
    """
    try:
        from backend.notifications import get_service

        language = request.language or "fr"
        notifications = get_service().notify_stage_changed(
            {
                "name": request.name,
                "telephone": request.telephone,
                "email": request.email,
                "language": language,
            },
            old_stage=request.old_stage,
            new_stage=request.new_stage,
            programme=request.programme,
            opted_in_whatsapp=request.opted_in_whatsapp,
        )
        return {"status": "processed", "odoo_lead_id": request.odoo_lead_id, "notifications": notifications}
    except Exception as exc:  # filet ultime : best-effort.
        logger.warning("[crm/stage-changed] notifications non envoyées : %s", exc)
        return {"status": "error", "detail": str(exc), "notifications": None}


@app.post("/profile", response_model=ProfileResponse)
def profile(request: ProfileRequest) -> ProfileResponse:
    """Analyse la conversation et extrait le profil entrepreneur (via Groq).

    Les 5 derniers messages sont envoyés au LLM, qui renvoie un JSON strict.
    En cas de JSON invalide -> 422 ; si infos insuffisantes -> confiance < 0.5
    et programme_recommande = null.
    """
    if not request.messages:
        raise HTTPException(status_code=422, detail="Le champ 'messages' est requis et non vide.")

    # On n'analyse que les 5 derniers messages de l'historique.
    convo = "\n".join(f"{m.role}: {m.content}" for m in request.messages[-5:])

    try:
        # JSON mode Groq pour fiabiliser la sortie ; le parseur reste un filet.
        llm = get_llm().bind(response_format={"type": "json_object"})
        response = llm.invoke(
            [
                SystemMessage(content=PROFILE_SYSTEM_PROMPT),
                HumanMessage(content=f"Conversation :\n{convo}"),
            ]
        )
    except EnvironmentError as exc:
        # Clé GROQ_API_KEY absente.
        logger.error("Configuration manquante : %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))
    except Exception:  # pragma: no cover - filet de sécurité (appel LLM)
        logger.exception("Erreur lors de l'appel au modèle pour /profile")
        raise HTTPException(status_code=500, detail="Erreur lors de l'analyse du profil.")

    raw = response.content if isinstance(response.content, str) else str(response.content)

    try:
        data = _parse_json_object(raw)
    except ValueError as exc:
        logger.error("JSON invalide depuis le modèle : %s | brut=%r", exc, raw[:500])
        raise HTTPException(status_code=422, detail="Le modèle n'a pas renvoyé de JSON valide.")

    # Normalisation de la confiance dans [0, 1].
    try:
        confiance = max(0.0, min(1.0, float(data.get("confiance", 0.0))))
    except (TypeError, ValueError):
        confiance = 0.0

    # Normalisation du token de programme (ex. "Lalla Home" -> "Lalla_Home").
    programme = _normalize_programme(data.get("programme_recommande"))
    # Contrat : sous 0.5 de confiance, pas de programme recommandé.
    if confiance < 0.5:
        programme = None

    try:
        return ProfileResponse(
            session_id=request.session_id,
            profil=data.get("profil"),
            secteur=data.get("secteur"),
            besoin=data.get("besoin"),
            ville=data.get("ville"),
            programme_recommande=programme,
            raison=data.get("raison", ""),
            confiance=confiance,
        )
    except ValidationError as exc:
        # Valeurs hors énumération renvoyées par le modèle.
        logger.error("Profil non conforme : %s | data=%r", exc, data)
        raise HTTPException(status_code=422, detail="Profil extrait non conforme au schéma.")
