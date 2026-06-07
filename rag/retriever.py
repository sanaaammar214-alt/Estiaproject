"""Récupération des chunks pertinents depuis la vector store ChromaDB.

Expose :
    - ``get_vector_store`` : charge la base persistée (singleton).
    - ``get_retriever`` : retriever LangChain top-k.
    - ``retrieve_with_scores`` : chunks + scores de similarité (pour l'API).
"""
from __future__ import annotations

from functools import lru_cache
from typing import List, Tuple

from langchain_chroma import Chroma
from langchain_core.documents import Document

from rag import config
from rag.ingest import _build_embeddings, store_exists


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


def retrieve_with_scores(query: str, k: int = config.TOP_K) -> List[Tuple[Document, float]]:
    """Récupère les ``k`` chunks les plus pertinents avec leur score.

    Args:
        query: la requête utilisateur.
        k: nombre de chunks à récupérer.

    Returns:
        Liste de couples ``(Document, score)`` ; le score est normalisé
        dans ``[0, 1]`` (1 = très pertinent).

    Raises:
        ValueError: si la requête est vide.
    """
    if not query or not query.strip():
        raise ValueError("La requête est vide.")
    store = get_vector_store()
    return store.similarity_search_with_relevance_scores(query, k=k)
