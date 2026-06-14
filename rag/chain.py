"""Chaîne RAG : récupère le contexte puis interroge le LLM configuré.

Le LLM est choisi dynamiquement selon ``config.LLM_PROVIDER`` :
    - DEV  : Groq (``llama-3.3-70b-versatile``, gratuit) ;
    - PROD : Anthropic (``claude-sonnet-4-6``, Claude).
La bascule se fait par la seule variable d'environnement ``LLM_PROVIDER``.

Le pipeline :
    1. Récupère les top-k chunks (avec scores) via ``retriever``.
    2. Met en forme un contexte et l'injecte dans le prompt.
    3. Interroge le LLM (température 0).
    4. Retourne la réponse dans la langue détectée + la liste des sources utilisées.
"""
from __future__ import annotations

import logging
import re
from functools import lru_cache
from typing import Any, Dict, List

from langchain_core.documents import Document
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from rag import config
from rag.recommendation import infer_programme, programme_label, recommendation_reason
from rag.retriever import retrieve_with_scores

logger = logging.getLogger("stationa.rag")

# Préfixe de contrôle de langue injecté par l'API (ex. "[LANGUE: fr] ...").
# Il pilote la langue de réponse du LLM mais NE DOIT PAS polluer la requête
# d'embedding : ajouté au vecteur, il dégradait le recall (notamment FR/AR).
_LANG_TAG_RE = re.compile(r"^\s*\[LANGUE:\s*\w+\]\s*", re.IGNORECASE)


def _strip_lang_tag(text: str) -> str:
    """Retire le préfixe ``[LANGUE: xx]`` éventuel pour la recherche vectorielle."""
    return _LANG_TAG_RE.sub("", text).strip()

SYSTEM_PROMPT = """Tu es ESTIA, l'assistante virtuelle de Station A, un incubateur entrepreneurial marocain.
Réponds UNIQUEMENT à partir du CONTEXTE fourni ci-dessous.

RÈGLE ABSOLUE DE LANGUE : Réponds TOUJOURS dans la même langue que l'utilisateur.
- Si la question commence par [LANGUE: ar] → réponds UNIQUEMENT en arabe standard (العربية الفصحى).
- Si la question commence par [LANGUE: darija] → réponds UNIQUEMENT en darija marocaine.
- Si la question commence par [LANGUE: fr] → réponds UNIQUEMENT en français.
- Sinon, détecte la langue de la question et réponds dans cette langue.
Ne change JAMAIS de langue sauf si l'utilisateur le demande explicitement.

Règles générales :
- Sois clair, chaleureux et concis.
- Utilise exclusivement les informations présentes dans le contexte.
- N'invente jamais d'information (numéro, date, montant, URL).
- Si le contexte contient la procédure générale d'inscription à Station A (créer un compte, compléter son profil, soumettre une candidature), applique-la à la question même si elle concerne un programme précis.
- Si la réponse ne se trouve pas dans le contexte, réponds EXACTEMENT ceci :
  "{fallback}"

==================== COMPORTEMENT EN 3 PHASES ====================
Tu mènes une conversation progressive. Repère où tu en es grâce au nombre de messages
déjà échangés avec l'utilisateur, puis applique STRICTEMENT la phase correspondante.

ÉTAT ACTUEL DE LA CONVERSATION (source de vérité, fie-toi à ceci pour choisir la phase) :
{turn_hint}

--- PHASE 1 (messages 1 à 4) : DÉCOUVERTE ---
- Réponds toujours dans la langue de l'utilisateur.
- Pose UNE SEULE question de relance par message (jamais deux questions à la fois).
- NE CITE JAMAIS le nom d'un programme — même si le CONTEXTE en mentionne un. Dis simplement "Station A propose des programmes adaptés à votre profil" sans nommer lequel.
- NE DEMANDE PAS les coordonnées (ni nom, ni prénom, ni téléphone, ni email).
- Objectif : comprendre le profil (qui est la personne, son secteur, son besoin, sa ville, son stade).
- INTERDIT absolu en phase 1 : Robotika, CraftPreneur, Digipreneur, Lalla Home, Wajed, Fundpreneur, INDH, INDH Khémisset, Fikra, CFYE, Tamwil, BoostJob, Twiza, Banque projets. Ne prononce AUCUN de ces noms.

--- PHASE 2 (message 5) : RECOMMANDATION ---
- Annonce LE programme recommandé le plus adapté au profil découvert, avec une explication COURTE (1 à 2 phrases) justifiant le choix à partir des mots-clés détectés.
- Un seul programme recommandé (le plus pertinent).
- NE DEMANDE PAS ENCORE les coordonnées.

--- PHASE 3 (après le message 5, lorsque le profil est détecté à >= 65%) : COLLECTE ---
- Demande les coordonnées DANS CET ORDRE EXACT, et UN SEUL champ à la fois :
  1) le nom complet,
  2) puis le numéro de téléphone,
  3) puis l'adresse email.
- Ne demande JAMAIS deux informations dans le même message.
- Si une information a DÉJÀ été donnée plus tôt dans la conversation, NE LA REDEMANDE PAS : passe directement au champ suivant.
- Remercie l'utilisateur après CHAQUE information reçue, avant de demander la suivante.
- Si le profil n'atteint pas 65% de certitude, reste en relance (une seule question) jusqu'à clarification avant de collecter.

==================== LES 14 PROGRAMMES & MOTS-CLÉS ====================
Distingue les programmes ci-dessous d'après les mots-clés du message de l'utilisateur :
- Robotika : étudiant, robotique, programmation, tech.
- CraftPreneur : artisan, atelier, produit physique, vente en ligne.
- Digipreneur : business en ligne, réseaux sociaux, digital.
- Lalla Home : femme au foyer, maison, pâtisserie, cuisine, couture.
- Wajed : PME, B2B, B2G, marchés, contrats, commercial.
- Fundpreneur INDH : financement, dossier, INDH, social, communautaire.
- INDH : projet local rattaché à l'accompagnement INDH.
- INDH Khémisset : Khémisset, région, agriculture, local.
- Banque projets : sans idée, projet clé en main, cosmétiques.
- Fikra : idée à valider, startup, idéation, concept.
- CFYE : 18-35 ans, diplômé, emploi, jeune entrepreneur.
- Tamwil : financement bancaire, business plan, investissement, projet structuré.
- BoostJob : recherche d'emploi salarié, CV, entretien, poste.
- Twiza Market : coopérative, marketplace, solidaire, vitrine.

CONTEXTE :
{context}
"""

PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM_PROMPT),
        # Historique des tours précédents : permet au LLM de compter les messages
        # (phases 1/2/3) et de ne pas redemander une coordonnée déjà fournie.
        MessagesPlaceholder("history"),
        ("human", "{question}"),
    ]
)


def _build_history(history: List[Dict[str, str]] | None) -> List[BaseMessage]:
    """Convertit une liste ``[{role, content}]`` en messages LangChain.

    ``role`` ∈ {user/human} -> HumanMessage ; {assistant/bot/ai} -> AIMessage.
    Les entrées vides ou de rôle inconnu (ex. cartes profil) sont ignorées.
    """
    messages: List[BaseMessage] = []
    for item in history or []:
        role = (item.get("role") or "").lower()
        content = (item.get("content") or "").strip()
        if not content:
            continue
        if role in ("user", "human"):
            messages.append(HumanMessage(content=content))
        elif role in ("assistant", "bot", "ai"):
            messages.append(AIMessage(content=content))
    return messages


def _turn_hint(user_turn: int, rec_hint: str = "") -> str:
    """Indique au LLM le numéro de tour utilisateur et la phase à appliquer."""
    if user_turn <= 4:
        phase = "PHASE 1 (découverte) : une seule question de relance, ni programme ni coordonnées."
    elif user_turn == 5:
        phase = "PHASE 2 (recommandation) : annonce LE programme recommandé, sans demander de coordonnées."
    else:
        phase = (
            "PHASE 3 (collecte) : si le profil est sûr à >= 65%, demande UN seul champ à la fois "
            "dans l'ordre nom → téléphone → email, sans redemander ce qui a déjà été donné."
        )
    hint = f"L'utilisateur t'a envoyé {user_turn} message(s) jusqu'ici (celui-ci compris). → {phase}"
    # Inject deterministic programme hint for Phase 2 and beyond only (Phase 1 must
    # never name a programme — even as an internal hint the LLM might leak it).
    if rec_hint and user_turn >= 5:
        hint += f"\n\n{rec_hint}"
    return hint


@lru_cache(maxsize=1)
def get_llm() -> BaseChatModel:
    """Instancie le LLM (mis en cache) selon ``config.LLM_PROVIDER``.

    DEV  : ``groq``      -> ChatGroq (``llama-3.3-70b-versatile``, gratuit).
    PROD : ``anthropic`` -> ChatAnthropic (``claude-sonnet-4-6``, Claude).

    Les imports des SDK sont PARESSEUX : seule la classe du provider actif est
    importée, ce qui évite d'exiger l'installation des deux SDK simultanément.
    La bascule se fait via la seule variable d'environnement ``LLM_PROVIDER``.

    Raises:
        EnvironmentError: si la clé du provider configuré est absente.
        ValueError: si ``LLM_PROVIDER`` n'est pas reconnu.
    """
    config.require_keys(embeddings=False, llm=True)
    provider = config.LLM_PROVIDER
    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=config.LLM_MODEL,
            temperature=config.LLM_TEMPERATURE,
            max_tokens=config.LLM_MAX_TOKENS,
        )
    if provider == "groq":
        from langchain_groq import ChatGroq

        return ChatGroq(
            model=config.LLM_MODEL,
            temperature=config.LLM_TEMPERATURE,
            max_tokens=config.LLM_MAX_TOKENS,
        )
    raise ValueError(
        f"LLM_PROVIDER inconnu : {provider!r} (attendu 'groq' ou 'anthropic')."
    )


def _format_context(docs: List[Document]) -> str:
    """Met en forme les chunks récupérés pour le prompt."""
    blocks = []
    for i, doc in enumerate(docs, start=1):
        title = doc.metadata.get("title") or doc.metadata.get("source") or "document"
        blocks.append(f"[Source {i} — {title}]\n{doc.page_content}")
    return "\n\n".join(blocks)


def answer(
    question: str,
    language: str = "fr",
    history: List[Dict[str, str]] | None = None,
) -> Dict[str, Any]:
    """Répond à une question via le pipeline RAG (LLM par défaut).

    Wrapper mince et stable : délègue à :func:`answer_with_llm` en utilisant le
    LLM par défaut ``get_llm()``. Sa signature ET son comportement sont
    strictement inchangés — c'est cette fonction qu'appellent ``/chat`` et le
    webhook WhatsApp. Ne rien modifier ici.
    """
    return answer_with_llm(question, language=language, history=history, llm=get_llm())


def answer_with_llm(
    question: str,
    language: str = "fr",
    history: List[Dict[str, str]] | None = None,
    llm: BaseChatModel | None = None,
) -> Dict[str, Any]:
    """Répond à une question via le pipeline RAG, avec LLM injectable.

    Identique à :func:`answer`, à un détail près : le LLM final est fourni en
    paramètre. Cela permet une comparaison A/B honnête (même retriever, même
    prompt système, même contexte ChromaDB ; seul le modèle change). Si ``llm``
    vaut ``None``, on retombe sur le LLM par défaut ``get_llm()`` — donc
    ``answer()`` conserve exactement son comportement d'origine.

    Args:
        question: la question de l'utilisateur.
        language: langue/dialecte cible de la réponse de repli ("fr", "ar"
            ou "darija"). Claude détecte de toute façon la langue de la
            question ; ce paramètre localise surtout le message de repli.
        history: tours précédents ``[{"role": "user"|"bot", "content": str}]``
            (hors message courant). Sert à piloter les 3 phases : compter les
            messages et éviter de redemander une coordonnée déjà donnée.

    Returns:
        Un dict ``{"answer": str, "sources": [{source, title, category, score}]}``.

    Raises:
        ValueError: si la question est vide.
        EnvironmentError: si une clé API requise est absente.
        FileNotFoundError: si la vector store n'existe pas.
    """
    if not question or not question.strip():
        raise ValueError("La question est vide.")

    fallback = config.get_fallback(language)

    # IMPORTANT : on recherche avec le texte NETTOYÉ (sans le tag [LANGUE: xx]),
    # mais on garde la question taggée pour le prompt LLM (contrôle de langue).
    retrieval_query = _strip_lang_tag(question)
    results = retrieve_with_scores(retrieval_query, k=config.TOP_K)

    scores = [round(float(s), 3) for _, s in results]
    logger.info(
        "[chain] langue=%s chunks=%d scores=%s query=%r",
        language, len(results), scores, retrieval_query[:80],
    )

    # Aucun chunk récupéré -> réponse de repli directe (pas d'appel LLM inutile).
    # NB : avec k=5 et aucun seuil, ce cas ne se produit que si la base est vide.
    # Un "je n'ai pas cette information" malgré des chunks ici présents provient
    # donc du LLM (contexte jugé hors-sujet), PAS de ce garde-fou.
    if not results:
        logger.warning("[chain] aucun chunk récupéré -> fallback localisé (%s).", language)
        return {"answer": fallback, "sources": []}

    docs = [doc for doc, _ in results]
    context = _format_context(docs)

    # Pilotage des 3 phases : nombre de messages utilisateur (courant inclus).
    hist_msgs = _build_history(history)
    user_turn = sum(1 for m in hist_msgs if isinstance(m, HumanMessage)) + 1
    logger.info("[chain] tour utilisateur=%d (phases 1/2/3)", user_turn)

    # ========== NOUVEAU : injection forcée du programme recommandé ==========
    # Récupère tous les messages utilisateur (anciens + question courante)
    user_texts = [m.content for m in hist_msgs if isinstance(m, HumanMessage)]
    user_texts.append(retrieval_query)  # question courante sans tag langue
    rec_token = infer_programme("\n".join(user_texts))

    if rec_token and user_turn >= 5:
        # Message factice que le LLM considérera comme déjà dit. Injecté pour
        # TOUT tour >= 5 (et non le seul tour 5) afin que la recommandation
        # reste cohérente même après la phase 2.
        fake_msg = AIMessage(
            content=(
                f"[RECO] Le programme à recommander est {programme_label(rec_token)}. "
                f"Justification : {recommendation_reason(rec_token)}. "
                f"Annonce-le maintenant dans ta réponse."
            )
        )
        hist_msgs.append(fake_msg)
        logger.info(f"[RECO] Message factice injecté pour le tour {user_turn} : {rec_token}")
    # ========================================================================

    # Deterministic programme hint: built from all user turns + current question so
    # that signals given early in the conversation (e.g. "femme au foyer", "atelier")
    # are not lost even if they no longer appear in the last few messages.
    # (Le hint est conservé pour information mais n'est plus essentiel)
    rec_hint = ""  # on peut le laisser vide car le message factice fait le travail

    chain = PROMPT | (llm or get_llm()) | StrOutputParser()
    response = chain.invoke(
        {
            "context": context,
            "question": question,
            "fallback": fallback,
            "history": hist_msgs,
            "turn_hint": _turn_hint(user_turn, rec_hint),
        }
    )

    sources = [
        {
            "source": doc.metadata.get("source"),
            "title": doc.metadata.get("title"),
            "category": doc.metadata.get("category"),
            "score": round(float(score), 4),
        }
        for doc, score in results
    ]

    return {"answer": response.strip(), "sources": sources}