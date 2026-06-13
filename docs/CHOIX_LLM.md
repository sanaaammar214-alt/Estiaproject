# Choix du LLM — Llama 3.3 70B vs Qwen3 (note pour la soutenance)

> Synthèse honnête, à l'usage du jury : pourquoi Llama 3.3 70B est le modèle de
> démonstration, ce que Qwen3 pourrait apporter, et pourquoi l'architecture rend
> la bascule triviale. Les chiffres en bas sont à coller après exécution du
> script de comparaison — preuve empirique plutôt qu'affirmation.

---

## 1. Pourquoi Llama 3.3 70B est le modèle de démo

- **Gratuit** sur Groq (phase DEV), sans coût par requête pendant le développement
  et la soutenance.
- **Rapide** : Groq sert Llama 3.3 70B à très haut débit (~800 tokens/s annoncés),
  ce qui donne des réponses quasi instantanées en démonstration live.
- **Déjà intégré et testé** : c'est le modèle par défaut de `rag/config.py`
  (`LLM_PROVIDER=groq` → `llama-3.3-70b-versatile`), couvert par la suite de tests
  et par `scripts/test_estia.py`. Aucun risque de régression le jour J.
- **Multilingue suffisant** : gère le français, l'arabe standard et la darija de
  façon satisfaisante sur notre périmètre (incubateur marocain).

## 2. Ce que Qwen3 apporte (en théorie)

- **Couverture multilingue très large** : la série Qwen3 est entraînée sur 40+
  langues, avec une réputation de bonne tenue sur l'**arabe** et, par extension,
  un potentiel sur la **darija**.
- **Modèle de raisonnement** : Qwen3 32B sait « réfléchir » (blocs `<think>`) ;
  utile pour des questions complexes, mais au prix de latence — désactivable via
  `reasoning_effort=none` (ce que fait notre script de comparaison pour rester
  équitable).
- **À nuancer honnêtement** : sur le **français**, les deux modèles se comportent
  de manière quasi identique sur nos questions ; le gain éventuel de Qwen se
  jouerait surtout sur l'arabe/darija, et reste à **prouver** sur notre jeu de
  données, pas à présupposer.
- **Coût** : Qwen3 32B sur Groq n'est pas gratuit (tarif à l'usage), contrairement
  à Llama en phase DEV — un facteur pour un projet étudiant.

## 3. Argument clé : un modèle interchangeable sans refonte

L'architecture repose sur **LangChain** + une **variable d'environnement**
`LLM_PROVIDER` (et `LLM_MODEL`). Conséquences :

- Basculer de Llama à Qwen (ou à Claude en PROD) ne demande **aucune modification
  de code** : on change une variable dans `.env`.
- Le pipeline RAG (retriever ChromaDB, prompt système, gestion des 3 phases,
  repli localisé) est **indépendant du LLM**. C'est ce qui permet une comparaison
  A/B honnête : *seul le modèle final change, tout le reste est identique.*
- Preuve technique : la fonction `rag.chain.answer_with_llm(question, language,
  history, llm)` accepte un LLM injectable. `answer()` (utilisée par `/chat` et le
  webhook WhatsApp) n'est qu'un mince wrapper qui lui passe le LLM par défaut —
  comportement de démo **strictement inchangé**.

## 4. Comment reproduire la comparaison

```bash
# Pré-requis : ChromaDB ingéré (python -m rag.ingest) et GROQ_API_KEY dans .env
python scripts/compare_llm.py
```

Le script interroge **le même pipeline RAG** avec Llama puis Qwen sur 16 questions
réelles (français / arabe / darija + cas hors-périmètre et ambigus), puis génère :

- `data/comparisons/comparison_llm.md` — tableau côte à côte question par question ;
- `data/comparisons/comparison_llm.json` — données brutes ;
- un récapitulatif chiffré dans la console.

Pour chaque réponse, le script vérifie automatiquement : la **langue respectée**,
le **repli correct** sur les questions hors-périmètre (pas d'hallucination), la
**latence**, et que les **sources récupérées sont identiques** entre les deux
modèles (contrôle de cohérence du pipeline).

## 5. Résultats empiriques (à compléter après exécution)

> ⚠️ **Note d'honnêteté méthodologique** : la comparaison porte sur un **petit jeu
> de 16 questions**. C'est **indicatif**, pas un benchmark rigoureux. Les chiffres
> ci-dessous servent à étayer une décision, pas à établir une vérité générale.

Coller ici le récapitulatif affiché par le script (et/ou un extrait de
`comparison_llm.md`) :

| Critère                         | Llama 3.3 70B | Qwen3 32B |
|---------------------------------|:-------------:|:---------:|
| Bonne langue (/16)              |  _à remplir_  | _à remplir_ |
| Repli correct hors-périmètre    |  _à remplir_  | _à remplir_ |
| Relance sur question ambiguë    |  _à remplir_  | _à remplir_ |
| Latence moyenne (s)             |  _à remplir_  | _à remplir_ |

**Décision** : _à compléter_ — on bascule sur Qwen **uniquement si** il améliore
nettement l'arabe/darija (bonne langue + repli) **sans** dégrader la latence ni le
français de façon rédhibitoire. Sinon, Llama 3.3 70B reste le choix de démo
(gratuit, rapide, déjà éprouvé). Dans tous les cas, la bascule reste une simple
variable `.env`.
