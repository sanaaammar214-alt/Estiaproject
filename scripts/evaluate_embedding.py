"""Évaluation comparative du retrieval : modèle GÉNÉRIQUE vs FINE-TUNÉ.

But (soutenance) : démontrer CHIFFRES À L'APPUI que le fine-tuning de
l'embedding model améliore la récupération du bon chunk pour des questions
métier (FR / arabe / darija).

Protocole :
    1. On dispose d'un petit corpus de chunks (extraits de data/knowledge-base/,
       repris du jeu de paires) et d'un jeu de questions test étiquetées avec
       le bon chunk attendu (le « gold »).
    2. Pour chaque modèle (générique puis fine-tuné) :
         - encoder tous les chunks (préfixe ``passage:``),
         - encoder chaque question (préfixe ``query:``),
         - classer les chunks par similarité cosinus décroissante.
    3. Mesurer deux métriques classiques de retrieval :
         - Top-1 accuracy : le bon chunk est-il en 1ʳᵉ position ?
         - MRR (Mean Reciprocal Rank) : 1/rang du bon chunk, moyenné. Récompense
           le fait de remonter le bon chunk même s'il n'est pas tout en haut.
    4. Afficher un tableau comparatif et générer un PNG matplotlib.

Ce script est AUTONOME et en lecture seule : il ne touche ni au RAG ni à
ChromaDB. Si le modèle fine-tuné n'existe pas encore, il l'explique et n'évalue
que le modèle générique (baseline).

Usage :
    python scripts/evaluate_embedding.py
    python scripts/evaluate_embedding.py --finetuned data/models/e5-stationia-finetuned
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PAIRS = PROJECT_ROOT / "data" / "training" / "embedding_pairs.json"
DEFAULT_FINETUNED = PROJECT_ROOT / "data" / "models" / "e5-stationia-finetuned"
DEFAULT_PNG = PROJECT_ROOT / "data" / "models" / "comparaison.png"

BASE_MODEL = "intfloat/multilingual-e5-base"


def load_corpus_and_queries(pairs_path: Path):
    """Construit le corpus de chunks et le jeu de questions test.

    Returns:
        chunks: liste des chunks UNIQUES (le corpus à fouiller).
        queries: liste de tuples (question, index_du_bon_chunk, langue).
    """
    with pairs_path.open(encoding="utf-8") as fh:
        raw = json.load(fh)
    pairs = [p for p in raw if isinstance(p, dict) and "question" in p and "chunk" in p]

    # Corpus = chunks uniques (en conservant l'ordre d'apparition).
    chunks: list[str] = []
    chunk_index: dict[str, int] = {}
    for p in pairs:
        if p["chunk"] not in chunk_index:
            chunk_index[p["chunk"]] = len(chunks)
            chunks.append(p["chunk"])

    # Chaque paire devient une question test, étiquetée avec l'index de son chunk.
    queries = [(p["question"], chunk_index[p["chunk"]], p.get("lang", "?")) for p in pairs]
    return chunks, queries


def evaluate_model(model_path: str, chunks: list[str], queries: list) -> dict:
    """Encode corpus + questions et calcule Top-1 accuracy et MRR.

    Args:
        model_path: nom HuggingFace ou chemin local du modèle.
        chunks: corpus de chunks.
        queries: liste de (question, gold_index, langue).

    Returns:
        Dict avec ``top1``, ``mrr`` et le détail par langue.
    """
    from sentence_transformers import SentenceTransformer, util

    model = SentenceTransformer(model_path, device="cpu")

    # Préfixes e5 cohérents avec le RAG et l'entraînement.
    chunk_emb = model.encode(
        [f"passage: {c}" for c in chunks],
        convert_to_tensor=True,
        normalize_embeddings=True,
    )
    query_emb = model.encode(
        [f"query: {q}" for q, _, _ in queries],
        convert_to_tensor=True,
        normalize_embeddings=True,
    )

    # Matrice de similarité cosinus questions x chunks.
    sims = util.cos_sim(query_emb, chunk_emb)

    hits_top1 = 0
    reciprocal_ranks = []
    per_lang: dict[str, list[int]] = {}

    for i, (_, gold, lang) in enumerate(queries):
        # Indices des chunks triés par similarité décroissante.
        ranking = sims[i].argsort(descending=True).tolist()
        rank = ranking.index(gold) + 1  # rang (1 = meilleur) du bon chunk
        if rank == 1:
            hits_top1 += 1
        reciprocal_ranks.append(1.0 / rank)
        per_lang.setdefault(lang, []).append(1 if rank == 1 else 0)

    n = len(queries)
    return {
        "top1": hits_top1 / n,
        "mrr": sum(reciprocal_ranks) / n,
        "per_lang": {lg: sum(v) / len(v) for lg, v in per_lang.items()},
        "n": n,
    }


def print_table(baseline: dict, finetuned: dict | None) -> None:
    """Affiche un tableau comparatif lisible dans le terminal."""
    print("\n" + "=" * 60)
    print(" COMPARAISON RETRIEVAL — générique vs fine-tuné")
    print("=" * 60)
    print(f" Corpus : questions test = {baseline['n']}\n")

    header = f" {'Métrique':<22}{'Générique':>14}{'Fine-tuné':>14}"
    print(header)
    print(" " + "-" * (len(header) - 1))

    def row(label: str, key: str) -> None:
        b = f"{baseline[key]:.3f}"
        f = f"{finetuned[key]:.3f}" if finetuned else "  —  "
        print(f" {label:<22}{b:>14}{f:>14}")

    row("Top-1 accuracy", "top1")
    row("MRR", "mrr")

    # Détail par langue (Top-1).
    print("\n Top-1 par langue :")
    langs = sorted(baseline["per_lang"])
    for lg in langs:
        b = f"{baseline['per_lang'][lg]:.3f}"
        f = (
            f"{finetuned['per_lang'].get(lg, float('nan')):.3f}"
            if finetuned
            else "  —  "
        )
        print(f"   {lg:<20}{b:>14}{f:>14}")
    print("=" * 60 + "\n")


def make_plot(baseline: dict, finetuned: dict | None, png_path: Path) -> None:
    """Génère un graphique comparatif (barres) et l'enregistre en PNG."""
    import matplotlib

    matplotlib.use("Agg")  # backend sans affichage (serveur / CPU)
    import matplotlib.pyplot as plt

    metrics = ["Top-1 accuracy", "MRR"]
    base_vals = [baseline["top1"], baseline["mrr"]]
    ft_vals = [finetuned["top1"], finetuned["mrr"]] if finetuned else [0, 0]

    x = range(len(metrics))
    width = 0.35

    fig, ax = plt.subplots(figsize=(7, 5))
    ax.bar([i - width / 2 for i in x], base_vals, width, label="Générique", color="#9aa0a6")
    if finetuned:
        ax.bar([i + width / 2 for i in x], ft_vals, width, label="Fine-tuné", color="#1a73e8")

    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Score")
    ax.set_title("RAG Station A — retrieval avant / après fine-tuning")
    ax.set_xticks(list(x))
    ax.set_xticklabels(metrics)
    ax.legend()

    # Valeurs au-dessus des barres.
    for i, v in enumerate(base_vals):
        ax.text(i - width / 2, v + 0.02, f"{v:.2f}", ha="center", fontsize=9)
    if finetuned:
        for i, v in enumerate(ft_vals):
            ax.text(i + width / 2, v + 0.02, f"{v:.2f}", ha="center", fontsize=9)

    png_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(png_path, dpi=120)
    print(f"Graphique comparatif enregistré : {png_path}")


def main() -> None:
    """Point d'entrée CLI."""
    parser = argparse.ArgumentParser(
        description="Évaluation comparative du retrieval (générique vs fine-tuné)."
    )
    parser.add_argument("--pairs", type=Path, default=DEFAULT_PAIRS)
    parser.add_argument("--finetuned", type=Path, default=DEFAULT_FINETUNED)
    parser.add_argument("--png", type=Path, default=DEFAULT_PNG)
    args = parser.parse_args()

    chunks, queries = load_corpus_and_queries(args.pairs)

    print(f"Évaluation du modèle GÉNÉRIQUE ({BASE_MODEL}) ...")
    baseline = evaluate_model(BASE_MODEL, chunks, queries)

    finetuned = None
    if args.finetuned.exists():
        print(f"Évaluation du modèle FINE-TUNÉ ({args.finetuned}) ...")
        finetuned = evaluate_model(str(args.finetuned), chunks, queries)
    else:
        print(
            f"\n[INFO] Modèle fine-tuné introuvable dans {args.finetuned}.\n"
            "       Lancez d'abord : python scripts/train_embedding.py\n"
            "       Seule la baseline (générique) est évaluée pour l'instant.\n"
        )

    print_table(baseline, finetuned)
    make_plot(baseline, finetuned, args.png)


if __name__ == "__main__":
    main()
