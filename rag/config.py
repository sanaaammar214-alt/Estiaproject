"""Configuration centrale du système RAG Station A.

Toutes les constantes (chemins, modèles, paramètres de chunking et de
récupération) sont définies ici afin que les modules `ingest`, `retriever`
et `chain` partagent la même source de vérité.

Les variables d'environnement sont chargées depuis le fichier `.env`.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# --- Chemins ---
PROJECT_ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE_BASE_DIR = PROJECT_ROOT / "data" / "knowledge-base"
CHROMA_DIR = PROJECT_ROOT / "data" / "chroma_db"
COLLECTION_NAME = "stationa_kb"

# --- Modèles & fournisseurs ---
# =============================================================================
# La bascule dev -> prod se pilote UNIQUEMENT par deux variables .env :
# ``LLM_PROVIDER`` et ``EMBEDDING_PROVIDER`` (aucune modification de code).
#   - DEV (gratuit)       : LLM_PROVIDER=groq        + EMBEDDING_PROVIDER=huggingface
#   - PROD (soutenance)   : LLM_PROVIDER=anthropic   + EMBEDDING_PROVIDER=voyage
# Le modèle par défaut découle du provider, mais reste surchargeable via
# ``LLM_MODEL`` / ``EMBEDDING_MODEL`` dans .env si besoin.
# =============================================================================
LLM_PROVIDER = (os.getenv("LLM_PROVIDER") or "groq").strip().lower()
EMBEDDING_PROVIDER = (os.getenv("EMBEDDING_PROVIDER") or "huggingface").strip().lower()

# Modèle LLM par défaut selon le provider.
_DEFAULT_LLM_MODEL = {
    "groq": "llama-3.3-70b-versatile",     # gratuit (dev)
    "anthropic": "claude-sonnet-4-6",       # Claude (prod)
}
LLM_MODEL = (os.getenv("LLM_MODEL") or _DEFAULT_LLM_MODEL.get(LLM_PROVIDER, _DEFAULT_LLM_MODEL["groq"]))

# Modèle d'embeddings par défaut selon le provider.
# e5 multilingue -> meilleur recall cross-lingue (darija). Nécessite les
# préfixes "query:" / "passage:" (gérés par _E5Embeddings dans ingest.py).
_DEFAULT_EMBEDDING_MODEL = {
    "huggingface": "intfloat/multilingual-e5-base",  # local, gratuit (dev)
    "voyage": "voyage-3",                              # Voyage AI (prod)
}
EMBEDDING_MODEL = (
    os.getenv("EMBEDDING_MODEL")
    or _DEFAULT_EMBEDDING_MODEL.get(EMBEDDING_PROVIDER, _DEFAULT_EMBEDDING_MODEL["huggingface"])
)

LLM_TEMPERATURE = 0.0
LLM_MAX_TOKENS = 1024

# --- Récupération ---
TOP_K = 5

# --- Découpage (chunking) ---
# Cible : 200-400 tokens par chunk.
CHUNK_SIZE_TOKENS = 400
CHUNK_OVERLAP_TOKENS = 40
HEADERS_TO_SPLIT_ON = [("##", "section"), ("###", "subsection")]

# --- Réponses de repli (information absente du contexte), par langue ---
FALLBACK_ANSWERS = {
    "fr": "Je n'ai pas cette information, contactez-nous au 0630360322",
    "ar": "ليس لدي هذه المعلومة، يرجى الاتصال بنا على الرقم 0630360322",
    "darija": "ما عنديش هاد المعلومة، تواصلو معانا فالرقم 0630360322",
}
# Repli par défaut (français) — conservé pour compatibilité (règle n°9).
FALLBACK_ANSWER = FALLBACK_ANSWERS["fr"]


def get_fallback(language: str = "fr") -> str:
    """Retourne le message de repli dans la langue demandée (fr par défaut)."""
    return FALLBACK_ANSWERS.get(language, FALLBACK_ANSWERS["fr"])

# --- Clés API (chargées depuis .env) ---
# PHASE DEV : seul Groq (LLM) nécessite une clé ; les embeddings HuggingFace
# tournent en local sans clé.
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
# PROD (soutenance) : clés Voyage + Anthropic.
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
VOYAGE_API_KEY = os.getenv("VOYAGE_API_KEY")


def require_keys(*, embeddings: bool = True, llm: bool = True) -> None:
    """Vérifie la présence des clés API nécessaires selon les providers actifs.

    La clé exigée dépend de ``LLM_PROVIDER`` / ``EMBEDDING_PROVIDER`` :
        - groq        -> GROQ_API_KEY
        - anthropic   -> ANTHROPIC_API_KEY
        - huggingface -> aucune clé (modèle local)
        - voyage      -> VOYAGE_API_KEY

    Args:
        embeddings: exiger la clé d'embeddings (aucune pour HuggingFace local).
        llm: exiger la clé du LLM selon le provider configuré.

    Raises:
        EnvironmentError: si une clé requise est absente.
    """
    missing = []
    if llm:
        if LLM_PROVIDER == "anthropic" and not ANTHROPIC_API_KEY:
            missing.append("ANTHROPIC_API_KEY")
        elif LLM_PROVIDER == "groq" and not GROQ_API_KEY:
            missing.append("GROQ_API_KEY")
    if embeddings:
        # HuggingFace tourne en local -> aucune clé requise.
        if EMBEDDING_PROVIDER == "voyage" and not VOYAGE_API_KEY:
            missing.append("VOYAGE_API_KEY")
    if missing:
        raise EnvironmentError(
            "Clé(s) API manquante(s) dans .env : " + ", ".join(missing)
        )
