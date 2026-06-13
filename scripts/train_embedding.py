"""Fine-tuning de l'embedding model du RAG Station A (PREUVE DE FAISABILITÉ).

Objectif pédagogique (soutenance) : adapter le modèle d'embedding générique
``intfloat/multilingual-e5-base`` au JARGON MÉTIER de Station A — noms de
programmes (Fikra, Twiza, INDH/B2G), vocabulaire d'incubation et darija
translittérée — afin d'améliorer la pertinence de la récupération (retrieval)
du RAG.

POURQUOI le fine-tuning d'embedding ?
    Le RAG repose sur une recherche par similarité : une question est encodée
    en vecteur, puis comparée aux vecteurs des chunks. Si le modèle ne
    « comprend » pas que « bghit nbi3 lmontojat dyali » (darija) parle de la
    même chose que « Twiza Market », il récupère le mauvais chunk et le LLM
    répond à côté. Fine-tuner l'embedding rapproche, dans l'espace vectoriel,
    les questions de leurs bons chunks.

MÉTHODE : MultipleNegativesRankingLoss (MNRL)
    Pour chaque paire (question, bon_chunk) du batch, MNRL utilise les chunks
    des AUTRES paires du même batch comme négatifs implicites. On n'a donc
    besoin que de paires POSITIVES (pas d'annotation de négatifs) — idéal quand
    on a peu de données, comme ici. C'est la loss de référence pour entraîner
    des modèles de retrieval.

CONTRAINTES : tourne sur CPU, peu d'epochs, dataset volontairement petit.
NE MODIFIE PAS le RAG existant : ce script est autonome et écrit un nouveau
modèle dans ``data/models/``. Le brancher dans ``rag/config.py`` se fait
séparément, une fois la faisabilité démontrée.

Usage :
    python scripts/train_embedding.py
    python scripts/train_embedding.py --epochs 4 --output data/models/e5-stationia-finetuned
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

# --- Chemins par défaut (indépendants du dossier courant) ---------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PAIRS = PROJECT_ROOT / "data" / "training" / "embedding_pairs.json"
DEFAULT_OUTPUT = PROJECT_ROOT / "data" / "models" / "e5-stationia-finetuned"

# Modèle de base à fine-tuner. IDENTIQUE à celui du RAG (rag/config.py) pour que
# le modèle fine-tuné reste un drop-in remplacement.
BASE_MODEL = "intfloat/multilingual-e5-base"


def load_pairs(pairs_path: Path) -> list[dict]:
    """Charge les paires (question, chunk) depuis le JSON.

    Le fichier peut contenir un objet ``_comment`` (documentation) en tête :
    on ne garde que les objets possédant À LA FOIS ``question`` et ``chunk``.
    """
    with pairs_path.open(encoding="utf-8") as fh:
        raw = json.load(fh)

    pairs = [p for p in raw if isinstance(p, dict) and "question" in p and "chunk" in p]
    if not pairs:
        raise ValueError(f"Aucune paire valide trouvée dans {pairs_path}")
    return pairs


def build_examples(pairs: list[dict]):
    """Transforme les paires en ``InputExample`` pour sentence-transformers.

    IMPORTANT — préfixes e5 : les modèles ``intfloat/e5`` attendent
    ``query:`` devant une requête et ``passage:`` devant un document. Le RAG
    applique déjà ces préfixes (cf. ``rag/ingest.py`` -> ``_E5Embeddings``).
    On les reproduit ICI pour entraîner le modèle dans les MÊMES conditions
    qu'à l'inférence ; sinon le fine-tuning optimiserait un usage différent
    de celui du RAG.
    """
    from sentence_transformers import InputExample

    examples = []
    for p in pairs:
        question = f"query: {p['question']}"
        chunk = f"passage: {p['chunk']}"
        # texts=[ancre, positif] : MNRL traite les positifs des autres paires
        # du batch comme négatifs implicites.
        examples.append(InputExample(texts=[question, chunk]))
    return examples


def train(pairs_path: Path, output_dir: Path, epochs: int, batch_size: int) -> Path:
    """Lance le fine-tuning et sauvegarde le modèle.

    Args:
        pairs_path: chemin du JSON des paires d'entraînement.
        output_dir: dossier de sauvegarde du modèle fine-tuné.
        epochs: nombre de passes sur le dataset (peu : dataset petit).
        batch_size: taille de batch (impacte le nombre de négatifs MNRL).

    Returns:
        Le chemin du modèle sauvegardé.
    """
    # Imports lourds (torch) chargés ici pour que --help reste instantané.
    from torch.utils.data import DataLoader
    from sentence_transformers import SentenceTransformer, losses

    print(f"[1/5] Chargement des paires depuis {pairs_path} ...")
    pairs = load_pairs(pairs_path)
    print(f"      {len(pairs)} paires (question, chunk) chargées.")

    print(f"[2/5] Construction des InputExample (préfixes e5 query:/passage:) ...")
    examples = build_examples(pairs)

    print(f"[3/5] Chargement du modèle de base '{BASE_MODEL}' (CPU) ...")
    # device='cpu' : entraînement sans GPU, conforme à la contrainte de la PoC.
    model = SentenceTransformer(BASE_MODEL, device="cpu")

    # DataLoader mélangé : crucial pour MNRL afin que les négatifs implicites
    # changent à chaque batch. drop_last évite un dernier batch de taille 1
    # (MNRL a besoin d'au moins 2 exemples pour avoir un négatif).
    train_dataloader = DataLoader(
        examples, shuffle=True, batch_size=batch_size, drop_last=True
    )
    train_loss = losses.MultipleNegativesRankingLoss(model)

    # 10 % du total en warmup : montée progressive du learning rate (stabilité).
    steps_per_epoch = max(1, len(train_dataloader))
    warmup_steps = max(1, int(steps_per_epoch * epochs * 0.1))

    print(
        f"[4/5] Entraînement : {epochs} epochs, batch={batch_size}, "
        f"{steps_per_epoch} steps/epoch, warmup={warmup_steps} ..."
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    model.fit(
        train_objectives=[(train_dataloader, train_loss)],
        epochs=epochs,
        warmup_steps=warmup_steps,
        output_path=str(output_dir),
        show_progress_bar=True,
    )

    print(f"[5/5] Modèle fine-tuné sauvegardé dans {output_dir}")
    return output_dir


def main() -> None:
    """Point d'entrée CLI."""
    parser = argparse.ArgumentParser(
        description="Fine-tuning de l'embedding model du RAG Station A (CPU, MNRL)."
    )
    parser.add_argument(
        "--pairs",
        type=Path,
        default=DEFAULT_PAIRS,
        help=f"JSON des paires d'entraînement (défaut : {DEFAULT_PAIRS}).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Dossier de sauvegarde du modèle (défaut : {DEFAULT_OUTPUT}).",
    )
    parser.add_argument(
        "--epochs", type=int, default=4, help="Nombre d'epochs (défaut : 4)."
    )
    parser.add_argument(
        "--batch-size", type=int, default=8, help="Taille de batch (défaut : 8)."
    )
    args = parser.parse_args()

    train(
        pairs_path=args.pairs,
        output_dir=args.output,
        epochs=args.epochs,
        batch_size=args.batch_size,
    )


if __name__ == "__main__":
    main()
