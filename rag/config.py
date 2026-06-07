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

# --- Modèles ---
# =============================================================================
# PHASE DEV (gratuit) — remplacer par Voyage + Claude avant soutenance
# =============================================================================
# Embeddings : HuggingFace en local (gratuit, multilingue FR/AR/darija).
# e5 multilingue -> meilleur recall cross-lingue (darija). Nécessite les
# préfixes "query:" / "passage:" (gérés par _E5Embeddings dans ingest.py).
EMBEDDING_MODEL = "intfloat/multilingual-e5-base"
# LLM : Groq (gratuit en dev).
LLM_MODEL = "llama-3.3-70b-versatile"
#
# PROD (soutenance) — basculer vers :
#   EMBEDDING_MODEL = "voyage-3"        # langchain_voyageai.VoyageAIEmbeddings
#   LLM_MODEL = "claude-sonnet-4-6"     # langchain_anthropic.ChatAnthropic
# =============================================================================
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
    """Vérifie la présence des clés API nécessaires.

    Args:
        embeddings: exiger la clé d'embeddings (aucune en phase dev : local).
        llm: exiger la clé du LLM (GROQ_API_KEY en phase dev).

    Raises:
        EnvironmentError: si une clé requise est absente.
    """
    missing = []
    # PHASE DEV : embeddings HuggingFace locaux -> aucune clé requise.
    # PROD : décommenter pour exiger la clé Voyage.
    #   if embeddings and not VOYAGE_API_KEY:
    #       missing.append("VOYAGE_API_KEY")
    if llm and not GROQ_API_KEY:
        missing.append("GROQ_API_KEY")
    if missing:
        raise EnvironmentError(
            "Clé(s) API manquante(s) dans .env : " + ", ".join(missing)
        )
