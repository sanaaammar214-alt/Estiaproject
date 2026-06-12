"""Récupération des chunks pertinents depuis la vector store ChromaDB.

Expose :
    - ``get_vector_store`` : charge la base persistée (singleton).
    - ``get_retriever`` : retriever LangChain top-k.
    - ``retrieve_with_scores`` : chunks + scores de similarité (pour l'API).
"""
from __future__ import annotations

import logging
from functools import lru_cache
from typing import List, Optional, Tuple

from langchain_chroma import Chroma
from langchain_core.documents import Document

from rag import config
from rag.ingest import _build_embeddings, store_exists

logger = logging.getLogger("stationa.rag")


@lru_cache(maxsize=1)
def get_vector_store() -> Chroma:
    """Charge la vector store persistée (mise en cache pour réutilisation).

    Raises:
        FileNotFoundError: si la base n'a pas encore été créée.
    """
    config.require_keys(embeddings=True, llm=False)
    if not store_exists():
        raise FileNotFoundError(
            f"Vector store introuvable dans {config.CHROMA_DIR}. "
            "Lancez d'abord : python -m rag.ingest"
        )
    embeddings = _build_embeddings()
    return Chroma(
        collection_name=config.COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(config.CHROMA_DIR),
    )


def get_retriever(k: int = config.TOP_K):
    """Retourne un retriever LangChain (top-k par similarité).

    Args:
        k: nombre de chunks à récupérer.
    """
    return get_vector_store().as_retriever(search_kwargs={"k": k})


def retrieve_with_scores(
    query: str,
    k: int = config.TOP_K,
    score_threshold: Optional[float] = None,
) -> List[Tuple[Document, float]]:
    """Récupère les ``k`` chunks les plus pertinents avec leur score.

    Args:
        query: la requête utilisateur.
        k: nombre de chunks à récupérer.
        score_threshold: seuil de pertinence minimum (0 à 1). ``None`` (défaut)
            = AUCUN filtrage. ⚠️ Laissé désactivé volontairement : un seuil trop
            élevé rejetait les chunks FR/AR (le recall cross-lingue e5 donne des
            scores plus bas en arabe qu'en français). Les scores sont loggés
            ci-dessous pour calibrer un éventuel seuil sans rien rejeter à l'aveugle.

    Returns:
        Liste de couples ``(Document, score)`` ; le score est normalisé
        dans ``[0, 1]`` (1 = très pertinent).

    Raises:
        ValueError: si la requête est vide.
    """
    if not query or not query.strip():
        raise ValueError("La requête est vide.")
    store = get_vector_store()
    results = store.similarity_search_with_relevance_scores(query, k=k)

    logger.info(
        "[retriever] q=%r k=%d -> %d chunks | scores=%s",
        query[:80], k, len(results), [round(float(s), 3) for _, s in results],
    )

    if score_threshold is not None:
        kept = [(doc, s) for doc, s in results if s >= score_threshold]
        logger.info(
            "[retriever] seuil=%.2f -> %d/%d chunks conservés",
            score_threshold, len(kept), len(results),
        )
        return kept
    return results
