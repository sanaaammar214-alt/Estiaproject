"""Chaîne RAG : récupère le contexte puis interroge Claude.

Le pipeline :
    1. Récupère les top-k chunks (avec scores) via ``retriever``.
    2. Met en forme un contexte et l'injecte dans le prompt.
    3. Interroge Claude (``claude-sonnet-4-6``, température 0).
    4. Retourne la réponse en français + la liste des sources utilisées.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Any, Dict, List

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq

from rag import config
from rag.retriever import retrieve_with_scores

SYSTEM_PROMPT = """Tu es l'assistant virtuel de Station A, un incubateur entrepreneurial marocain.
Réponds UNIQUEMENT à partir du CONTEXTE fourni ci-dessous.

Règles :
- Réponds TOUJOURS dans la même langue / le même dialecte que la question :
  français → français, arabe standard → arabe, darija marocaine → darija.
- Sois clair, chaleureux et concis.
- Utilise exclusivement les informations présentes dans le contexte.
- N'invente jamais d'information (numéro, date, montant, URL).
- Si le contexte contient la procédure générale d'inscription à Station A (créer un compte, compléter son profil, soumettre une candidature), applique-la à la question même si elle concerne un programme précis.
- Si la réponse ne se trouve pas dans le contexte, réponds EXACTEMENT ceci :
  "{fallback}"

CONTEXTE :
{context}
"""

PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM_PROMPT),
        ("human", "{question}"),
    ]
)


@lru_cache(maxsize=1)
def get_llm() -> ChatGroq:
    """Instancie le LLM (mis en cache).

    PHASE DEV : Groq (gratuit), clé lue depuis ``GROQ_API_KEY``.
    PROD (soutenance) : remplacer par ``ChatAnthropic`` (Claude).

    Raises:
        EnvironmentError: si la clé du LLM est absente.
    """
    config.require_keys(embeddings=False, llm=True)
    return ChatGroq(
        model=config.LLM_MODEL,
        temperature=config.LLM_TEMPERATURE,
        max_tokens=config.LLM_MAX_TOKENS,
    )


def _format_context(docs: List[Document]) -> str:
    """Met en forme les chunks récupérés pour le prompt."""
    blocks = []
    for i, doc in enumerate(docs, start=1):
        title = doc.metadata.get("title") or doc.metadata.get("source") or "document"
        blocks.append(f"[Source {i} — {title}]\n{doc.page_content}")
    return "\n\n".join(blocks)


def answer(question: str, language: str = "fr") -> Dict[str, Any]:
    """Répond à une question via le pipeline RAG.

    Args:
        question: la question de l'utilisateur.
        language: langue/dialecte cible de la réponse de repli ("fr", "ar"
            ou "darija"). Claude détecte de toute façon la langue de la
            question ; ce paramètre localise surtout le message de repli.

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
    results = retrieve_with_scores(question, k=config.TOP_K)

    # Aucun chunk récupéré -> réponse de repli directe (pas d'appel LLM inutile).
    if not results:
        return {"answer": fallback, "sources": []}

    docs = [doc for doc, _ in results]
    context = _format_context(docs)

    chain = PROMPT | get_llm() | StrOutputParser()
    response = chain.invoke(
        {
            "context": context,
            "question": question,
            "fallback": fallback,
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
