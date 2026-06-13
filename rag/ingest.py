"""Ingestion de la base de connaissances Station A dans ChromaDB.

Étapes :
    1. Lire chaque fichier Markdown et son frontmatter YAML (métadonnées du chunk).
    2. Découper le contenu sur les titres Markdown (``##``, ``###``).
    3. Sous-découper les sections trop longues pour viser 200-400 tokens.
    4. Générer les embeddings en local via HuggingFace (``intfloat/multilingual-e5-base``).
       (PROD : basculer vers Voyage AI ``voyage-3`` — voir ``rag/config.py``.)
    5. Persister la vector store dans ``data/chroma_db/``.

La base n'est PAS recréée si elle existe déjà (sauf avec ``--force``).

Usage :
    python -m rag.ingest            # crée la base si absente
    python -m rag.ingest --force    # reconstruit la base
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List

import frontmatter
from langchain_chroma import Chroma
from langchain_core.documents import Document

from rag import config

# Imports ML lourds (langchain_text_splitters -> sentence_transformers -> sklearn
# -> scipy -> torch) chargés PARESSEUSEMENT dans les fonctions qui en ont besoin.
# Les charger au niveau module ferait planter le démarrage de l'API (uvicorn) :
# ce module est importé par rag.retriever, lui-même importé au chargement de
# api.main, alors qu'aucun de ces poids lourds n'est requis pour servir l'API
# (seulement pour l'ingestion ou, paresseusement, à la première requête RAG).
if TYPE_CHECKING:  # uniquement pour le typage statique, jamais à l'exécution
    from langchain_huggingface import HuggingFaceEmbeddings


def _flatten_metadata(meta: Dict[str, Any]) -> Dict[str, Any]:
    """Convertit les métadonnées en types primitifs.

    ChromaDB n'accepte que str/int/float/bool : les listes (ex. ``tags``)
    sont jointes en chaîne de caractères.
    """
    flat: Dict[str, Any] = {}
    for key, value in meta.items():
        if isinstance(value, (list, tuple)):
            flat[key] = ", ".join(str(v) for v in value)
        elif isinstance(value, (str, int, float, bool)) or value is None:
            flat[key] = value
        else:
            flat[key] = str(value)
    return flat


def load_chunks(knowledge_base_dir: Path = config.KNOWLEDGE_BASE_DIR) -> List[Document]:
    """Charge les fichiers MD, lit le frontmatter et découpe en chunks.

    Args:
        knowledge_base_dir: dossier racine des fichiers Markdown.

    Returns:
        La liste des chunks sous forme de ``Document`` LangChain, chacun
        portant les métadonnées du frontmatter + la section d'origine.

    Raises:
        FileNotFoundError: si aucun fichier ``.md`` n'est trouvé.
    """
    # Import paresseux : éviter de charger sentence_transformers au démarrage de l'API.
    from langchain_text_splitters import (
        MarkdownHeaderTextSplitter,
        RecursiveCharacterTextSplitter,
    )

    md_files = sorted(knowledge_base_dir.rglob("*.md"))
    if not md_files:
        raise FileNotFoundError(f"Aucun fichier .md trouvé dans {knowledge_base_dir}")

    # 1) Découpe sur les titres Markdown (headers conservés -> chunks autonomes).
    header_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=config.HEADERS_TO_SPLIT_ON,
        strip_headers=False,
    )
    # 2) Sous-découpe (en tokens) les sections dépassant la cible de 400 tokens.
    token_splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
        chunk_size=config.CHUNK_SIZE_TOKENS,
        chunk_overlap=config.CHUNK_OVERLAP_TOKENS,
    )

    documents: List[Document] = []
    for path in md_files:
        try:
            post = frontmatter.load(str(path))
        except Exception as exc:  # frontmatter illisible -> on saute le fichier
            print(f"[WARN] Frontmatter illisible pour {path.name}: {exc}", file=sys.stderr)
            continue

        base_meta = _flatten_metadata(dict(post.metadata))
        base_meta["source"] = path.name
        base_meta["path"] = str(path.relative_to(config.PROJECT_ROOT))

        content = post.content.strip()
        if not content:
            continue

        header_chunks = header_splitter.split_text(content)
        sized_chunks = token_splitter.split_documents(header_chunks)

        for chunk in sized_chunks:
            merged = {**base_meta, **_flatten_metadata(chunk.metadata)}
            documents.append(Document(page_content=chunk.page_content, metadata=merged))

    print(f"{len(documents)} chunks générés à partir de {len(md_files)} fichiers.")
    return documents


def store_exists(persist_dir: Path = config.CHROMA_DIR) -> bool:
    """Indique si une vector store ChromaDB persistée existe déjà."""
    return persist_dir.exists() and any(persist_dir.iterdir())


def _build_embeddings():
    """Instancie les embeddings selon ``config.EMBEDDING_PROVIDER``.

    DEV  : ``huggingface`` -> e5 multilingue en local (gratuit, sans clé) ;
    PROD : ``voyage``      -> VoyageAIEmbeddings (``voyage-3``, clé requise).
    La bascule se fait via la seule variable d'environnement ``EMBEDDING_PROVIDER``.

    Les imports des SDK lourds (``langchain_huggingface`` charge
    sentence_transformers/torch) sont PARESSEUX : seul le provider actif est
    importé, ce qui évite d'exiger l'installation des deux SDK et n'alourdit pas
    le démarrage de l'API.
    """
    provider = config.EMBEDDING_PROVIDER
    if provider == "voyage":
        config.require_keys(embeddings=True, llm=False)
        from langchain_voyageai import VoyageAIEmbeddings

        # voyage-3 gère lui-même la distinction requête/document : pas de préfixe.
        return VoyageAIEmbeddings(model=config.EMBEDDING_MODEL)

    from langchain_huggingface import HuggingFaceEmbeddings

    class _E5Embeddings(HuggingFaceEmbeddings):
        """Embeddings e5 avec les préfixes ``query:`` / ``passage:`` requis.

        Les modèles ``intfloat/e5`` attendent ces préfixes pour distinguer les
        requêtes des documents ; sans eux, la qualité (surtout cross-lingue,
        ex. darija) chute fortement. La normalisation des vecteurs est activée
        pour fonctionner de pair avec l'espace cosinus.
        """

        def embed_documents(self, texts: List[str]) -> List[List[float]]:
            return super().embed_documents([f"passage: {t}" for t in texts])

        def embed_query(self, text: str) -> List[float]:
            return super().embed_query(f"query: {text}")

    return _E5Embeddings(
        model_name=config.EMBEDDING_MODEL,
        encode_kwargs={"normalize_embeddings": True},
    )


def ingest(force: bool = False) -> Chroma:
    """Crée (ou recharge) la vector store ChromaDB.

    Args:
        force: si ``True``, supprime puis reconstruit la base même si elle existe.

    Returns:
        L'instance ``Chroma`` prête à l'emploi.

    Raises:
        RuntimeError: si aucun chunk n'a pu être produit.
    """
    config.require_keys(embeddings=True, llm=False)
    embeddings = _build_embeddings()

    if store_exists() and not force:
        print(
            f"Vector store déjà présente dans {config.CHROMA_DIR} — ingestion ignorée. "
            "Utilisez --force pour reconstruire."
        )
        return Chroma(
            collection_name=config.COLLECTION_NAME,
            embedding_function=embeddings,
            persist_directory=str(config.CHROMA_DIR),
        )

    if force and store_exists():
        shutil.rmtree(config.CHROMA_DIR)
        print("Ancienne vector store supprimée (--force).")

    documents = load_chunks()
    if not documents:
        raise RuntimeError("Aucun chunk à indexer : ingestion interrompue.")

    config.CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    vector_store = Chroma.from_documents(
        documents=documents,
        embedding=embeddings,
        collection_name=config.COLLECTION_NAME,
        persist_directory=str(config.CHROMA_DIR),
        # Distance cosinus -> scores de pertinence propres dans [0, 1].
        collection_metadata={"hnsw:space": "cosine"},
    )
    print(f"Ingestion terminée : {len(documents)} chunks indexés dans {config.CHROMA_DIR}.")
    return vector_store


def main() -> None:
    """Point d'entrée CLI."""
    parser = argparse.ArgumentParser(
        description="Ingestion de la base de connaissances Station A dans ChromaDB."
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Reconstruit la vector store même si elle existe déjà.",
    )
    args = parser.parse_args()

    try:
        ingest(force=args.force)
    except Exception as exc:
        print(f"[ERREUR] Ingestion échouée : {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
