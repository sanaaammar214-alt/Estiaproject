# Fine-tuning de l'embedding model du RAG — Station A

> Module de **preuve de faisabilité** (PoC) pour la soutenance de PFE.
> Objectif : démontrer que l'adaptation de l'embedding model au **jargon métier**
> de Station A (programmes, vocabulaire d'incubation, **darija**) améliore la
> récupération (retrieval) du RAG, **sur CPU et avec peu de données**.

---

## 1. L'architecture RAG à trois couches d'optimisation

Un système RAG (Retrieval-Augmented Generation) peut être amélioré à trois
niveaux. Comprendre ces trois leviers permet de justifier **où** investir
l'effort.

```
                 Question utilisateur (FR / arabe / darija)
                              │
        ┌─────────────────────┼─────────────────────────────┐
        │                     ▼                              │
        │   ┌───────────────────────────────────────────┐   │
        │   │  COUCHE 1 — Prompt engineering            │   │
        │   │  Mise en forme du prompt, instructions,   │   │
        │   │  format de réponse, garde-fous, langue.   │   │
        │   └───────────────────────────────────────────┘   │
        │                     │                              │
        │                     ▼                              │
        │   ┌───────────────────────────────────────────┐   │
        │   │  COUCHE 2 — Embedding (RETRIEVAL)  ◀── ICI │   │
        │   │  Encodage question + chunks en vecteurs.  │   │
        │   │  Détermine QUELS chunks sont récupérés.   │   │
        │   └───────────────────────────────────────────┘   │
        │                     │                              │
        │                     ▼                              │
        │   ┌───────────────────────────────────────────┐   │
        │   │  COUCHE 3 — LLM (génération)              │   │
        │   │  Fine-tuning du modèle de langage qui     │   │
        │   │  rédige la réponse à partir des chunks.   │   │
        │   └───────────────────────────────────────────┘   │
        └────────────────────────────────────────────────────┘
                              │
                              ▼
                    Réponse ancrée (grounded)
```

| Couche | Levier | Coût | Effet |
|--------|--------|------|-------|
| 1. Prompt engineering | Réécriture du prompt | Très faible | Améliore le **style/format** de la réponse, pas le choix des chunks |
| 2. **Embedding (fine-tuning)** | Réentraîner l'encodeur | **Faible (CPU, peu de données)** | Améliore **directement** les chunks récupérés |
| 3. LLM (fine-tuning) | Réentraîner le LLM | Très élevé (GPU, gros corpus annoté) | Améliore la rédaction ; nécessite beaucoup de données |

---

## 2. Pourquoi le fine-tuning d'EMBEDDING est le levier le plus pertinent ici

Le maillon faible d'un RAG est presque toujours le **retrieval** : *« garbage
in, garbage out »*. Si le bon chunk n'est pas récupéré, même le meilleur LLM ne
peut pas répondre correctement — il n'a tout simplement pas l'information sous
les yeux.

Dans le contexte Station A, trois difficultés rendent le modèle générique
sous-optimal :

1. **Jargon métier** — « Fikra », « Twiza », « Wajed », « Tamwil », « INDH » sont
   des **noms propres de programmes**. Un modèle générique ne sait pas que
   « Fikra » = phase d'idéation, ni que « Twiza Market » est une marketplace
   solidaire.
2. **Multilinguisme FR / arabe** — les questions arrivent dans les deux langues.
3. **Darija translittérée** — *« bghit nlance startup f domaine dial e-commerce,
   ach ndir ? »*. La darija écrite en caractères latins est très peu représentée
   dans les corpus d'entraînement génériques : c'est là que l'écart est le plus
   grand.

Le fine-tuning d'embedding **rapproche, dans l'espace vectoriel**, ces formulations
métier/darija des chunks correspondants. C'est :

- **Rentable** : entraînable sur **CPU**, en quelques minutes, avec **30+ paires**
  seulement (vs des milliers d'exemples annotés pour fine-tuner un LLM).
- **Ciblé** : agit exactement sur le maillon faible (le retrieval).
- **Non destructif** : produit un **nouveau** modèle ; le RAG existant n'est pas
  modifié tant qu'on n'a pas validé le gain.

---

## 3. Méthode : MultipleNegativesRankingLoss (MNRL)

### Principe
On entraîne le modèle sur des **paires positives** `(question, bon_chunk)`. Pour
chaque paire d'un *batch*, MNRL considère les chunks de **toutes les autres
paires du même batch** comme des **négatifs implicites**. L'objectif : maximiser
la similarité question↔bon_chunk et minimiser la similarité question↔autres_chunks.

```
Batch de 4 paires :
   q1 ─▶ doit matcher c1   (et s'éloigner de c2, c3, c4)
   q2 ─▶ doit matcher c2   (et s'éloigner de c1, c3, c4)
   q3 ─▶ doit matcher c3   ...
   q4 ─▶ doit matcher c4   ...
```

### Pourquoi ce choix
- **Pas besoin d'annoter des négatifs** : on ne fournit que des positifs. Idéal
  quand les données sont rares (cas d'une PoC de PFE).
- **Loss de référence** pour entraîner des modèles de retrieval (sentence-transformers).
- **Efficace sur CPU** avec de petits batches.

### Détails d'implémentation (cf. `scripts/train_embedding.py`)
- **Modèle de base** : `intfloat/multilingual-e5-base` — le **même** que le RAG,
  pour un remplacement *drop-in*.
- **Préfixes e5** : les modèles e5 exigent `query:` devant une requête et
  `passage:` devant un document. On les applique à l'entraînement **comme à
  l'inférence** (cf. `rag/ingest.py → _E5Embeddings`), sinon on optimiserait un
  usage différent de celui du RAG.
- **CPU, peu d'epochs** (défaut : 4), `batch_size=8`, **warmup** à 10 % des steps.
- **Données** : `data/training/embedding_pairs.json` — 30+ paires FR / arabe /
  darija réparties sur Fikra, Twiza et B2G (INDH).

---

## 4. Comment lancer

### Pré-requis
```bash
pip install -r requirements.txt   # sentence-transformers, matplotlib, torch...
```

### Entraînement
```bash
# Valeurs par défaut : 4 epochs, sortie data/models/e5-stationia-finetuned/
python scripts/train_embedding.py

# Personnalisé
python scripts/train_embedding.py --epochs 4 --output data/models/e5-stationia-finetuned
```

### Évaluation comparative (avant / après)
```bash
python scripts/evaluate_embedding.py
```
Produit :
- un **tableau** dans le terminal (Top-1 accuracy et MRR, + détail par langue) ;
- un **graphique** `data/models/comparaison.png`.

> Si le modèle fine-tuné n'existe pas encore, l'évaluation affiche uniquement la
> **baseline** (modèle générique) et l'explique.

### Métriques mesurées
- **Top-1 accuracy** : proportion de questions pour lesquelles le **bon chunk**
  est classé en **1ʳᵉ position**.
- **MRR (Mean Reciprocal Rank)** : moyenne de `1/rang` du bon chunk. Récompense
  le fait de remonter le bon chunk même lorsqu'il n'est pas premier.

---

## 5. Résultats

> À compléter après avoir lancé `train_embedding.py` puis `evaluate_embedding.py`.
> Le tableau ci-dessous se remplit avec les valeurs affichées par le script ;
> le graphique est `data/models/comparaison.png`.

| Métrique | Générique | Fine-tuné | Gain |
|----------|-----------|-----------|------|
| Top-1 accuracy | _à mesurer_ | _à mesurer_ | _+…_ |
| MRR | _à mesurer_ | _à mesurer_ | _+…_ |

**Lecture attendue** : le gain le plus visible devrait porter sur les questions
en **darija** et sur les **noms de programmes**, là où le modèle générique peine
le plus. C'est le cœur de la démonstration de faisabilité.

> ⚠️ Honnêteté méthodologique pour le jury : ici, le jeu de test = le jeu
> d'entraînement (dataset PoC volontairement petit). Les chiffres démontrent la
> **faisabilité** et la capacité du modèle à mémoriser le jargon, **pas** une
> performance de production. Voir Perspectives.

---

## 6. Perspectives d'évolution

1. **Séparer train / test** : constituer un jeu de questions **non vues** à
   l'entraînement pour mesurer la vraie généralisation (et éviter le biais ci-dessus).
2. **Élargir le dataset** : plus de paires, plus de programmes (Wajed, Tamwil,
   CFYE, Craftpreneur…), plus de variété en darija (orthographes multiples).
3. **Négatifs « durs » (hard negatives)** : ajouter des chunks proches mais faux
   pour forcer le modèle à des distinctions plus fines.
4. **Brancher le modèle dans le RAG** : une fois le gain validé, pointer
   `EMBEDDING_MODEL` (dans `rag/config.py`) vers `data/models/e5-stationia-finetuned`
   puis **ré-ingérer** la base (`python -m rag.ingest --force`).
5. **Évaluer de bout en bout** : mesurer l'impact sur la **qualité des réponses
   finales** du RAG (pas seulement le retrieval), via un petit panel de questions.
6. **Suivre l'évolution prod** : en production (Voyage `voyage-3`), comparer le
   modèle fine-tuné local au modèle propriétaire pour arbitrer coût / performance.
```

> 🔒 **Le RAG existant n'est pas modifié par ce module.** Les scripts sont
> autonomes ; le branchement (point 4 ci-dessus) est une étape **séparée et
> réversible**.
