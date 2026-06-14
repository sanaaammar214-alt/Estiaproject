# Guide de formation — ESTIA, l'assistant RAG de Station A

**Auto-formation complète pour comprendre et présenter MON projet de A à Z**

*Document pédagogique — Sanaa Ammar — PFE Station A*

> **Comment lire ce guide.** Chaque fois qu'un terme technique apparaît pour la
> première fois (embedding, chunk, vector store, retrieval...), il est expliqué
> en une phrase simple dans un encadré **« En clair »**. Tous les exemples
> s'appuient sur le **code réel** du projet : les fichiers et les librairies
> sont cités à chaque fois.

---

# PARTIE 1 — Le projet en une page

## C'est quoi ESTIA ?

ESTIA est l'**assistante virtuelle intelligente** de Station A, un incubateur
entrepreneurial marocain. C'est un *chatbot* : l'utilisateur pose une question
en français, en arabe ou en **darija** (l'arabe dialectal marocain), et ESTIA
répond en se basant **uniquement** sur la documentation officielle de Station A
(ses 14 programmes, ses conditions d'éligibilité, sa FAQ...).

## Quel problème ça résout ?

Station A propose **14 programmes** d'accompagnement (Lalla Home, CraftPreneur,
Robotika, Tamwil, CFYE...). Un entrepreneur débutant ne sait pas lequel lui
correspond, et l'équipe humaine ne peut pas répondre 24h/24 à des centaines de
questions. ESTIA :

1. **Répond aux questions** sur les programmes, l'inscription, le financement —
   sans jamais inventer (pas de faux numéros, pas de fausses dates).
2. **Découvre le profil** de l'utilisateur au fil de la conversation et lui
   **recommande LE programme** le plus adapté.
3. **Collecte ses coordonnées** (nom → téléphone → email) et crée
   automatiquement un **lead** (un contact commercial) dans le CRM Odoo de
   Station A, pour que l'équipe le rappelle.

> **En clair — RAG (Retrieval-Augmented Generation).** C'est la technique au
> cœur du projet. Au lieu de laisser le modèle d'IA répondre « de mémoire »
> (ce qui le fait inventer), on lui **fournit d'abord les bons documents**
> (*Retrieval* = récupération), puis on lui demande de **rédiger** sa réponse
> à partir de ces documents (*Generation* = génération). Analogie : un examen
> « livre ouvert ». L'étudiant (le modèle) n'a pas besoin de tout savoir par
> cœur ; on lui ouvre la bonne page avant qu'il réponde.

## Schéma texte du flux global

```
Utilisateur (FR / AR / darija)
        │  "بغيت نمشي لقدام بمشروع ديالي" (je veux avancer avec mon projet)
        ▼
[1] API FastAPI  (api/main.py, endpoint POST /chat)
        │  • détecte la langue (FR / AR / darija)
        │  • ajoute un tag [LANGUE: darija] et récupère l'historique de session
        ▼
[2] Pipeline RAG  (rag/chain.py -> rag/retriever.py)
        │  • transforme la question en vecteur (embedding)
        │  • cherche les 5 passages les plus proches dans ChromaDB
        ▼
[3] Construction du prompt  (rag/chain.py)
        │  • met les 5 passages dans un "CONTEXTE"
        │  • ajoute le system prompt + l'historique + la phase de conversation
        ▼
[4] LLM  (Groq/Llama en dev, Claude en prod, température 0)
        │  • rédige la réponse DANS la langue de l'utilisateur
        │  • garde-fou : si l'info n'est pas dans le contexte -> message de repli
        ▼
[5] Réponse renvoyée au frontend React  +  sources citées
        │
        └──> en parallèle : moteur de recommandation déterministe
             (rag/recommendation.py) + création du lead dans Odoo CRM
```

---

# PARTIE 2 — Le pipeline RAG expliqué couche par couche

Le pipeline RAG est une chaîne de 7 étapes. On les détaille dans l'ordre.

## a) Ingestion des documents

**À quoi ça sert (mots simples).** Avant de pouvoir répondre, ESTIA doit
« avaler » et organiser toute la documentation de Station A. C'est l'ingestion :
on lit les fichiers, on les découpe, on les transforme en nombres et on les
range dans une base spécialisée.

> **En clair — Ingestion.** C'est la phase de préparation, faite **une seule
> fois** (ou quand la doc change). Comparable à un bibliothécaire qui range et
> indexe tous les livres avant l'ouverture de la bibliothèque.

**Comment c'est fait dans MON projet.**

- **Fichier concerné :** `rag/ingest.py`.
- **Librairie :** `python-frontmatter` pour lire les métadonnées, `langchain`
  pour le découpage et le stockage.
- La base de connaissances est un dossier de **28 fichiers Markdown** rangés
  dans `data/knowledge-base/`, organisés en 6 catégories : `programmes/`,
  `eligibilite/`, `faq/`, `services/`, `ressources/`, `organisation/`.
- Chaque fichier commence par un **frontmatter** (un en-tête YAML entre `---`)
  qui décrit le document.

> **En clair — Frontmatter.** Petit bloc d'information en haut d'un fichier qui
> dit « voici de quoi parle ce document » (titre, catégorie, tags). Comme la
> fiche cartonnée glissée au début d'un dossier.

**Mini-exemple concret** (extrait réel de
`data/knowledge-base/programmes/programme-lalla-home.md`) :

```
---
id: programme-lalla-home
title: Lalla Home — Autonomisation économique des femmes
category: programmes
tags: [femmes, formation, digitalisation, statut-juridique, autonomie]
last_updated: 2026-01
---

# Programme Lalla Home — Station A
## À qui s'adresse ce programme ?
Aux femmes souhaitant renforcer leur autonomie économique...
```

Dans `rag/ingest.py`, la fonction `load_chunks()` lit chaque fichier avec
`frontmatter.load(...)`, puis recopie `title`, `category`, `tags` dans les
**métadonnées** de chaque morceau. La fonction `_flatten_metadata()` aplatit les
listes (ex. `tags`) en texte, car **ChromaDB n'accepte que des types simples**
(str / int / float / bool).

## b) Découpage / chunking

**À quoi ça sert (mots simples).** Un document entier est trop long à donner au
modèle d'un coup, et trop imprécis pour la recherche. On le coupe donc en petits
morceaux autonomes : les **chunks**.

> **En clair — Chunk.** Un morceau de document, assez petit pour être précis,
> assez grand pour rester compréhensible tout seul. Analogie : au lieu de
> photocopier un livre entier, on découpe des fiches d'une demi-page, chacune
> sur un sujet précis.

**Pourquoi on découpe ?** Deux raisons : (1) la recherche est plus **précise**
— on retrouve LE paragraphe utile, pas tout le fichier ; (2) on **économise**
la place dans le prompt du modèle (qui est limité).

**Comment c'est fait dans MON projet.**

- **Fichier concerné :** `rag/ingest.py` (fonction `load_chunks`) +
  paramètres dans `rag/config.py`.
- **Découpage en 2 temps :**
  1. `MarkdownHeaderTextSplitter` (de `langchain_text_splitters`) coupe d'abord
     sur les **titres Markdown** `##` et `###` (`HEADERS_TO_SPLIT_ON` dans
     `config.py`). Chaque section devient un chunk qui garde son titre → il
     reste compréhensible isolément.
  2. `RecursiveCharacterTextSplitter.from_tiktoken_encoder` re-découpe les
     sections **trop longues** pour viser **400 tokens** par chunk
     (`CHUNK_SIZE_TOKENS = 400`), avec un **chevauchement de 40 tokens**
     (`CHUNK_OVERLAP_TOKENS = 40`).

> **En clair — Token.** Un « bout de mot » tel que le modèle le compte
> (environ 0,75 mot en français). 400 tokens ≈ 300 mots ≈ un bon paragraphe.

> **En clair — Overlap (chevauchement).** On fait se recouvrir légèrement deux
> chunks voisins (ici 40 tokens). Ainsi une phrase coupée en fin de chunk se
> retrouve aussi au début du suivant, et on ne « perd » pas l'info à la
> frontière. Analogie : des photos panoramiques qui se chevauchent pour qu'on
> puisse les recoller sans trou.

## c) Embedding

**À quoi ça sert (mots simples).** Un ordinateur ne « comprend » pas les mots,
il comprend les nombres. L'embedding transforme chaque chunk (et chaque
question) en une liste de nombres qui **capture son sens**.

> **En clair — Embedding.** Une façon de transformer un texte en une suite de
> nombres (un *vecteur*) telle que **deux textes qui parlent de la même chose
> ont des nombres proches**. Analogie : on donne à chaque phrase des
> coordonnées GPS dans une « carte des idées » ; « femme au foyer qui fait de
> la pâtisserie » et « cuisine à la maison » tombent dans le même quartier.

**Comment c'est fait dans MON projet.**

- **Fichier concerné :** `rag/ingest.py` (fonction `_build_embeddings` et la
  classe `_E5Embeddings`).
- **Modèle (dev) :** `intfloat/multilingual-e5-base`, exécuté **en local**,
  gratuit, sans clé API (librairie `langchain_huggingface` →
  `sentence-transformers`). Défini dans `rag/config.py`.
- **Modèle (prod) :** `voyage-3` de Voyage AI (basculé par variable
  d'environnement, voir Partie 4).

**Préfixes `query:` / `passage:`** — un détail crucial. La famille de modèles e5
exige qu'on préfixe les textes :
- les **documents** indexés sont préfixés `passage: ...`
  (`embed_documents` dans `_E5Embeddings`),
- les **questions** sont préfixées `query: ...` (`embed_query`).

Sans ces préfixes, la qualité **chute fortement**, surtout en cross-lingue. Le
code le fait automatiquement :

```python
class _E5Embeddings(HuggingFaceEmbeddings):
    def embed_documents(self, texts):
        return super().embed_documents([f"passage: {t}" for t in texts])
    def embed_query(self, text):
        return super().embed_query(f"query: {text}")
```

**Pourquoi un modèle multilingue pour la darija ?** Un utilisateur peut écrire
« bghit nbda mashrou3 » (je veux démarrer un projet) en darija, alors que la
doc est en français. Un modèle multilingue place la question darija **et** le
passage français au même endroit de la « carte des idées » : la recherche
fonctionne **d'une langue à l'autre** (cross-lingue). C'est ce qui permet à
ESTIA de répondre en darija à partir de documents écrits en français.

## d) Stockage vectoriel

**À quoi ça sert (mots simples).** Une fois les chunks transformés en vecteurs,
il faut les **ranger** dans une base capable de retrouver très vite « les
vecteurs les plus proches d'un vecteur donné ». C'est le rôle du *vector store*.

> **En clair — Vector store (base vectorielle).** Une base de données
> spécialisée non pas dans les mots-clés, mais dans la **proximité de sens**.
> On lui donne le vecteur d'une question, elle rend les chunks dont les
> vecteurs sont les plus proches. Analogie : un GPS qui trouve « les 5
> restaurants les plus proches de moi », mais en distance de *sens* au lieu de
> distance en mètres.

**Comment c'est fait dans MON projet.**

- **Outil :** **ChromaDB** (librairie `langchain_chroma`).
- **Persistance sur disque :** la base est écrite dans `data/chroma_db/`
  (`CHROMA_DIR` dans `config.py`), collection `stationa_kb`. Elle survit donc
  au redémarrage : on n'ingère qu'une fois. Le code ne reconstruit pas la base
  si elle existe déjà (sauf `python -m rag.ingest --force`).
- **Distance cosinus :** à la création, on passe
  `collection_metadata={"hnsw:space": "cosine"}`. La proximité de deux vecteurs
  est mesurée par l'**angle** entre eux, ce qui donne des scores propres dans
  `[0, 1]` (1 = très pertinent).

> **En clair — Distance cosinus.** Une manière de mesurer si deux vecteurs
> « pointent dans la même direction ». Peu importe la longueur du texte, seul
> le *sens* (la direction) compte. Idéal pour comparer une question courte à un
> paragraphe long.

## e) Retrieval / recherche

**À quoi ça sert (mots simples).** C'est l'étape « ouvrir la bonne page ». À
chaque question, on va chercher dans ChromaDB les quelques chunks les plus
pertinents.

> **En clair — Retrieval (récupération).** L'action de retrouver, parmi tous les
> chunks, ceux qui ressemblent le plus à la question. C'est le « R » de RAG.

**Comment c'est fait dans MON projet.**

- **Fichiers concernés :** `rag/retriever.py` (fonction
  `retrieve_with_scores`) appelée par `rag/chain.py`.
- **top_k = 5** (`TOP_K` dans `config.py`) : on récupère les **5 chunks** les
  plus proches. Assez pour couvrir la réponse, pas trop pour ne pas noyer le
  modèle.
- La recherche utilise `similarity_search_with_relevance_scores(query, k=5)` :
  elle rend les 5 chunks **avec leur score** de similarité.

> **En clair — Similarité.** Un nombre qui dit « à quel point ce chunk
> ressemble à la question » (0 = rien à voir, 1 = très proche).

**Le nettoyage du tag `[LANGUE: xx]` — un point subtil mais important.**
L'API préfixe la question d'un tag de langue, ex. `[LANGUE: darija] bghit...`.
Ce tag sert à piloter la langue de réponse du LLM, **mais il ne doit pas entrer
dans la recherche vectorielle** : ajouté au vecteur, il dégradait le *recall*
(le taux de bons chunks retrouvés), surtout en FR/AR. Dans `rag/chain.py`, la
fonction `_strip_lang_tag()` retire donc le tag **avant** la recherche, tout en
gardant la question taggée pour le prompt du LLM :

```python
retrieval_query = _strip_lang_tag(question)   # sans [LANGUE: xx] -> recherche
results = retrieve_with_scores(retrieval_query, k=config.TOP_K)
```

> **Note de conception (honnête).** Dans `retrieve_with_scores`, le
> `score_threshold` (seuil minimal) est **laissé à `None`** volontairement : un
> seuil trop haut rejetait les bons chunks arabes/français (le recall
> cross-lingue e5 donne des scores plus bas en arabe). On loggue les scores
> pour pouvoir calibrer plus tard, sans rien rejeter à l'aveugle.

## f) Construction du prompt

**À quoi ça sert (mots simples).** On a la question et les 5 bons chunks. Il
faut maintenant écrire la « consigne » envoyée au modèle : qui il est, ses
règles, le contexte (les chunks), l'historique, et la question.

> **En clair — Prompt.** Le texte d'instructions complet qu'on envoie au modèle.
> Analogie : la fiche de mission qu'on remet à un nouvel employé avant qu'il
> réponde au client.

**Comment c'est fait dans MON projet.**

- **Fichier concerné :** `rag/chain.py` (`SYSTEM_PROMPT`, `PROMPT`,
  `_format_context`).
- **Le contexte :** `_format_context()` assemble les 5 chunks en blocs
  `[Source 1 — titre] ... [Source 2 — titre] ...`. Ce bloc remplace `{context}`
  dans le system prompt.
- **Le system prompt** fixe l'identité (« Tu es ESTIA... »), la **règle absolue
  de langue** (réponds dans la langue de l'utilisateur), et la règle
  anti-invention (« Réponds UNIQUEMENT à partir du CONTEXTE »).

> **En clair — System prompt.** La partie du prompt qui définit le rôle et les
> règles permanentes du modèle, indépendamment de la question du jour.

**La conversation en 3 phases.** Le system prompt fait dérouler une
conversation progressive, pilotée par le nombre de messages (`_turn_hint` dans
`chain.py`) :
- **Phase 1 (messages 1–4) — Découverte :** une seule question de relance, on
  ne cite **aucun** programme, on ne demande **aucune** coordonnée.
- **Phase 2 (message 5) — Recommandation :** on annonce **LE** programme le plus
  adapté, avec une justification courte.
- **Phase 3 (après le message 5) — Collecte :** on demande les coordonnées
  **une à une**, dans l'ordre nom → téléphone → email, sans redemander ce qui a
  déjà été donné.

L'historique de conversation (`MessagesPlaceholder("history")`) est inséré entre
le system prompt et la question, ce qui permet au modèle de **compter les
messages** et de savoir dans quelle phase il est.

## g) Génération

**À quoi ça sert (mots simples).** C'est l'étape finale : le modèle de langage
(LLM) lit le prompt et **rédige** la réponse.

> **En clair — LLM (Large Language Model).** Un grand modèle d'IA entraîné à
> produire du texte. Ici il ne « sait » rien de Station A par lui-même : il se
> contente de **reformuler** ce qu'on lui a mis dans le CONTEXTE. C'est le « G »
> (Generation) de RAG.

**Comment c'est fait dans MON projet.**

- **Fichier concerné :** `rag/chain.py` (fonction `get_llm` et la chaîne
  `chain = PROMPT | llm | StrOutputParser()`).
- **Dev :** **Groq** avec `llama-3.3-70b-versatile` (gratuit, rapide).
- **Prod :** **Anthropic Claude** (`claude-sonnet-4-6`).
- La bascule se fait par **une seule** variable d'environnement `LLM_PROVIDER`
  (voir `config.py`). Les SDK sont importés **paresseusement** : seul le
  provider actif est chargé.
- **Température 0** (`LLM_TEMPERATURE = 0.0`) : la température règle le « hasard »
  du modèle. À 0, il est le plus **déterministe** et factuel possible — idéal
  pour ne pas broder.

> **En clair — Température.** Un curseur de créativité. Haut = réponses variées
> et inventives ; bas (0) = réponses stables et prévisibles. Pour un assistant
> factuel, on veut 0.

**Le garde-fou anti-hallucination.** Deux protections empêchent ESTIA
d'inventer :
1. **Si aucun chunk n'est récupéré** (base vide), `chain.py` renvoie
   directement le **message de repli** sans même appeler le LLM.
2. **Si l'info n'est pas dans le contexte**, le system prompt ordonne au modèle
   de répondre **exactement** le message de repli, **localisé** selon la langue
   (`get_fallback(language)` dans `config.py`) :

| Langue | Message de repli |
|---|---|
| fr | Je n'ai pas cette information, contactez-nous au 0630360322 |
| ar | ليس لدي هذه المعلومة، يرجى الاتصال بنا على الرقم 0630360322 |
| darija | ما عنديش هاد المعلومة، تواصلو معانا فالرقم 0630360322 |

> **En clair — Hallucination.** Quand un modèle d'IA invente une réponse
> plausible mais fausse. Le RAG + ce garde-fou réduisent fortement le risque :
> on préfère dire « je ne sais pas, appelez ce numéro » plutôt qu'inventer.

---

# PARTIE 3 — Les autres couches du projet (pas seulement le RAG)

Le RAG répond aux questions, mais le projet est plus large. Voici les autres
couches et **comment elles communiquent**.

## Le moteur de recommandation déterministe

- **Fichier :** `rag/recommendation.py`.
- **Rôle :** choisir **LE** programme (parmi les 14) à partir des mots de
  l'utilisateur, via des **règles ordonnées par priorité** (fonction
  `infer_programme`).
- **14 programmes :** Lalla Home, CraftPreneur, BoostJob, Robotika, Digipreneur,
  INDH, INDH Khémisset, Fundpreneur INDH, Fikra, Tamwil, Wajed, CFYE,
  Twiza Market, Banque projets.
- **Règles ordonnées :** les règles spécifiques passent **avant** les règles
  larges. Exemple : « Khémisset » → INDH Khémisset (règle 1) ; « coopérative »
  → Twiza Market (règle 2) ; « femme au foyer + pâtisserie » → Lalla Home
  (règle 3)... jusqu'au financement générique → Tamwil (règle 13). Cet ordre
  évite les confusions classiques (CraftPreneur vs Digipreneur, CFYE vs Tamwil).

> **En clair — Déterministe.** Pour la même entrée, on obtient **toujours** la
> même sortie. Pas de hasard.

**Pourquoi déterministe et pas le LLM seul ?** Un LLM pourrait recommander un
programme **différent** à chaque exécution, ou se laisser influencer par la
formulation. Pour une **démo de soutenance** et pour la cohérence métier, on
veut une recommandation **stable et explicable**. Le moteur de règles garantit
que `/chat` et `/profile` ne se contredisent jamais : dans `chain.py`, le
programme trouvé est même **réinjecté** dans la conversation comme un message
`[RECO]` à partir de la phase 2.

## L'API FastAPI

- **Fichier :** `api/main.py`. Framework **FastAPI**.
- **Endpoints principaux :**
  - `POST /chat` — le cœur : reçoit un message, appelle le pipeline RAG, renvoie
    la réponse + les sources + le `session_id`.
  - `POST /profile` — analyse une conversation : règles déterministes pour le
    programme + appel LLM (format JSON) pour les autres champs (profil, secteur,
    besoin, ville, email).
  - `POST /lead` — crée un lead et le pousse vers Odoo + notifications.
  - `POST /crm/stage-changed` — webhook de changement d'étape CRM.
  - `GET`/`POST /webhook/whatsapp` — réponse automatique aux messages WhatsApp
    via le même pipeline RAG.
  - `GET /health` — vérification de l'état du service.
- **Détection de langue FR/AR/darija** (`detect_language`) : si le texte
  contient des caractères arabes **et** des marqueurs darija (واش, بغيت,
  شنو...) → `darija` ; sinon arabe → `ar` ; en alphabet latin, si on trouve des
  marqueurs darija translittérés (`bghit`, `wach`, `bzaf`, `kayn`...) →
  `darija` ; sinon → `fr`. Les marqueurs ambigus (« fin », « kain », « labas »)
  ont été retirés pour éviter les faux positifs sur des phrases françaises.
- **Gestion de session :** l'historique **n'est pas** envoyé par le client. Il
  est stocké **côté serveur** par `session_id`, dans le dictionnaire
  `_SESSIONS` (max 20 messages : `_HISTORY_MAX`). Le client renvoie juste le
  même `session_id` d'un message à l'autre, et le serveur réinjecte
  l'historique dans le pipeline.

> **En clair — Endpoint.** Une « porte d'entrée » de l'API : une URL + une
> méthode (GET/POST) qui déclenche une action précise côté serveur.

> **En clair — Session.** Le fil d'une même conversation. Le `session_id` est
> l'étiquette qui permet au serveur de se souvenir des messages précédents de
> cet utilisateur.

## L'intégration Odoo CRM

- **Fichiers :** `backend/odoo/crm.py` (logique métier) et
  `backend/odoo/client.py` (client JSON-RPC).
- **Rôle :** chaque lead qualifié par ESTIA est **synchronisé** dans Odoo
  (Odoo 17), le CRM de Station A. La fonction `sync_lead()` : crée/retrouve le
  contact (`res.partner`, recherché par téléphone), crée la source UTM
  « ESTIA Chatbot », pose des **tags** (programme + pôle analytique B2G /
  B2B/B2C / Twiza), puis crée le `crm.lead` à l'étape « Qualifié par ESTIA ».
- **Dégradation gracieuse** — le point le plus important : si Odoo est **en
  panne**, le lead **n'est jamais perdu**. Dans `api/main.py`, l'appel à
  `sync_lead` est dans un `try/except` : en cas d'erreur, on loggue un warning,
  on met `odoo_status = "odoo_unavailable"`, **mais on renvoie quand même** le
  lead avec son `id` généré localement.

> **En clair — CRM.** Customer Relationship Management : l'outil où l'équipe
> commerciale suit ses contacts et prospects (les « leads »).

> **En clair — Dégradation gracieuse.** Quand une brique externe tombe, le
> système ne plante pas : il continue en mode réduit. Ici, panne Odoo = le lead
> est conservé localement, l'utilisateur ne voit rien.

## Le frontend React et le tableau de bord

- **Dossier :** `frontend/src/` (composants, pages, hooks, contexte, utils).
  L'appel à l'API est centralisé dans `frontend/src/utils/api.js`. Build avec
  **Vite** (serveur de dev sur `http://localhost:5173`).
- **Rôle :** l'interface de chat (l'utilisateur tape, voit les réponses, les
  sources) et un **tableau de bord** qui affiche les statistiques des leads
  (alimenté par `api/routes/odoo_dashboard.py`, monté comme routeur dans
  `main.py`).

## Comment ces couches communiquent

```
[React (Vite, :5173)]  --HTTP/JSON-->  [FastAPI (:8000)]
                                            │
        ┌───────────────────────────────────┼───────────────────────────┐
        ▼                                    ▼                           ▼
  [Pipeline RAG]                  [Reco déterministe]            [Odoo CRM]
  rag/chain.py                    rag/recommendation.py          backend/odoo/
  -> retriever -> ChromaDB        (règles prioritaires)          (JSON-RPC, leads)
  -> LLM (Groq/Claude)                                           + notifications
```

- Le **frontend** parle à l'**API** en HTTP/JSON (CORS autorisé via
  `CORS_ORIGINS`).
- L'**API** orchestre tout : elle appelle le **RAG** pour répondre, le **moteur
  de règles** pour la recommandation, et **Odoo** pour persister le lead.
- Le **RAG** et le **moteur de règles** partagent la même liste de programmes
  (`rag/recommendation.py`), et Odoo réutilise ces mêmes tokens — une seule
  source de vérité, donc pas d'incohérence entre les couches.

---

# PARTIE 4 — Ma contribution personnelle (pour l'oral)

Pour chaque choix, voici comment le **présenter comme TA décision réfléchie**,
en montrant que tu as pesé les alternatives.

## 1. RAG plutôt que LLM seul

> « J'ai choisi une architecture **RAG** plutôt qu'un LLM seul. Un LLM seul
> répond de mémoire et **invente** des numéros, des montants, des dates — c'est
> rédhibitoire pour un incubateur. Avec le RAG, le modèle répond **uniquement**
> à partir de la documentation officielle que je récupère dans ChromaDB, et un
> **garde-fou** lui fait dire "je n'ai pas cette information" plutôt que
> d'inventer. J'ai considéré le *fine-tuning* d'un modèle sur notre doc, mais
> c'est coûteux, lent à mettre à jour, et ça n'élimine pas l'hallucination ;
> le RAG se met à jour en ré-ingérant un simple fichier Markdown. »

## 2. ChromaDB plutôt que Pinecone

> « J'ai retenu **ChromaDB** plutôt qu'une base vectorielle cloud comme
> **Pinecone**. ChromaDB est **open source**, tourne **en local**, persiste sur
> disque (`data/chroma_db/`) et ne coûte rien — parfait pour un PFE et une
> donnée de taille modeste (28 documents). Pinecone est managé et scalable,
> mais payant, hébergé hors du Maroc (question de souveraineté des données) et
> surdimensionné ici. Mon architecture reste portable : il suffirait de changer
> la couche `retriever` pour migrer si le volume explosait. »

## 3. Un moteur de règles déterministe pour la recommandation

> « La recommandation de programme passe par un **moteur de règles
> déterministe** (`rag/recommendation.py`), pas par le LLM seul. Pour la même
> entrée, j'obtiens **toujours** le même programme : c'est **stable, explicable
> et démontrable** devant un jury. J'ai ordonné les règles par priorité pour
> gérer les cas ambigus (Khémisset avant INDH générique, coopérative →
> Twiza...). Le LLM, lui, garde ce qu'il fait de mieux : **rédiger** la réponse
> et mener la conversation. C'est une séparation des responsabilités assumée. »

## 4. Séparation dev/prod par variables d'environnement

> « J'ai conçu une bascule **dev → prod** pilotée par **deux variables
> d'environnement** seulement (`LLM_PROVIDER` et `EMBEDDING_PROVIDER`), sans
> toucher au code. En **dev**, tout est gratuit et local : Groq/Llama + e5
> HuggingFace. En **prod** (soutenance), je passe à Claude + Voyage AI pour la
> qualité. Les SDK sont importés **paresseusement** : on n'installe et ne charge
> que le provider actif. Ça rend le projet économique à développer et
> professionnel à déployer. »

## 5. Dégradation gracieuse

> « J'ai intégré une **dégradation gracieuse** sur les briques externes. Si Odoo
> est en panne, le lead **n'est jamais perdu** : il est conservé localement avec
> un statut `odoo_unavailable`, et l'utilisateur ne voit aucune erreur. Pareil
> pour les notifications et pour le pipeline RAG dans le webhook WhatsApp (message
> de repli). Je pars du principe qu'un système qui touche au business ne doit
> **jamais** perdre un prospect à cause d'une dépendance externe. »

## 6. (Bonus oral) Sécurité — pas de fuite d'exceptions

> « J'ai durci la **gestion des erreurs** des endpoints : je **loggue** la trace
> complète côté serveur (`logger.exception`) mais je ne renvoie au client qu'un
> **message générique** ("Erreur interne, réessayez plus tard"). Renvoyer
> `str(e)` exposait des détails internes (chemins, types d'exception) :
> c'est une fuite d'information exploitable. C'est corrigé sur `/chat`,
> `/profile` et `/crm/stage-changed`. »

---

# PARTIE 5 — 15 questions de jury avec réponses détaillées

## Choix du modèle d'embedding

**Q1. Pourquoi `multilingual-e5-base` et pas un modèle uniquement français ?**
R. Parce que les utilisateurs écrivent en français, arabe **et darija**, alors
que la doc est en français. e5 est **multilingue** : il place une question darija
et un passage français au même endroit de l'espace vectoriel, ce qui rend la
recherche **cross-lingue** possible. Un modèle FR seul échouerait sur la darija.

**Q2. Pourquoi les préfixes `query:` et `passage:` ? Que se passe-t-il sans
eux ?** R. La famille e5 a été entraînée avec ces préfixes pour distinguer une
**requête** d'un **document**. Sans eux, les vecteurs sont mal calibrés et le
recall chute, surtout en cross-lingue. Je les applique dans `_E5Embeddings`
(`rag/ingest.py`). En prod, je passe à `voyage-3` qui gère cette distinction
seul, donc je retire les préfixes — d'où l'intérêt d'avoir isolé cette logique.

## Méthode de chunking

**Q3. Pourquoi un double découpage (headers puis tokens) ?** R. Le
`MarkdownHeaderTextSplitter` coupe sur les titres `##`/`###` : chaque chunk
garde son titre et reste **autonome sémantiquement**. Mais une section peut être
longue, donc un second `RecursiveCharacterTextSplitter` la ramène à **400
tokens** max. C'est le meilleur des deux : structure logique **et** taille
maîtrisée.

**Q4. Pourquoi 400 tokens et un overlap de 40 ?** R. 400 tokens (~300 mots)
suffisent à contenir une réponse complète sans noyer le modèle ni gonfler le
prompt. L'**overlap** de 40 tokens (10 %) évite de perdre une phrase coupée à la
frontière de deux chunks : l'info chevauche les deux morceaux. Ces valeurs sont
centralisées dans `rag/config.py` (`CHUNK_SIZE_TOKENS`, `CHUNK_OVERLAP_TOKENS`).

## Gestion des erreurs

**Q5. Que renvoyez-vous au client quand le pipeline RAG plante ?** R. Un message
**générique** ("Erreur interne, réessayez plus tard", HTTP 500) ; la **trace
complète** est loggée côté serveur via `logger.exception`. Je n'expose jamais
`str(e)`, qui révélerait des détails internes exploitables. C'est appliqué sur
`/chat`, `/profile` et `/crm/stage-changed`.

**Q6. Que se passe-t-il si la base vectorielle est vide ou absente ?** R. Deux
filets : `get_vector_store()` lève une `FileNotFoundError` explicite si
`data/chroma_db/` n'existe pas (« lancez `python -m rag.ingest` ») ; et si la
recherche ne rend **aucun** chunk, `chain.py` renvoie directement le **message
de repli localisé** sans appeler le LLM — donc pas de réponse inventée, pas de
crash.

## Scalabilité

**Q7. ChromaDB tiendra-t-il si la doc passe de 28 à 10 000 documents ?** R. Pour
des dizaines de milliers de chunks, ChromaDB (index HNSW) reste performant en
local. Au-delà, ma couche `retriever.py` est **isolée** : je peux migrer vers
une base managée (Pinecone, Qdrant, pgvector) sans toucher au reste du pipeline.
L'architecture a été pensée pour cette portabilité.

**Q8. L'historique en mémoire (`_SESSIONS`) passe-t-il à l'échelle ?** R. Non, et
je l'assume comme **limite connue**. `_SESSIONS` est un dictionnaire en RAM :
simple et rapide pour la démo, mais perdu au redémarrage et non partagé entre
plusieurs instances. En production multi-serveurs, je le remplacerais par
**Redis** ou une base, avec une clé par `session_id` et une expiration.

## Sécurité

**Q9. Comment évitez-vous les fuites d'information dans les réponses d'erreur ?**
R. Voir Q5 : log serveur détaillé + message client générique, jamais `str(e)`.
J'ai fait un `grep` pour prouver qu'aucun endpoint ne renvoie plus de détail
d'exception.

**Q10. Le webhook WhatsApp est-il protégé ?** R. Oui. La vérification GET de Meta
compare `hub.verify_token` à `WHATSAPP_VERIFY_TOKEN` (sinon HTTP 403). Le POST
peut être protégé par un token en query. Et le CORS de l'API est restreint aux
origines de `CORS_ORIGINS` (le frontend), pas `*` en dur.

## Évaluation des performances / qualité des réponses

**Q11. Comment mesurez-vous la qualité du retrieval ?** R. Je loggue, à chaque
requête, les **scores de similarité** des 5 chunks (`[retriever] ... scores=...`
et `[chain] ... scores=...`). Ça me permet de voir si les bons passages
remontent et de **calibrer** un éventuel seuil. J'ai d'ailleurs constaté que les
scores arabes sont structurellement plus bas que les français — d'où mon choix
de **ne pas** mettre de seuil couperet (sinon je rejetterais de bons chunks AR).

**Q12. Comment garantissez-vous la qualité/stabilité des réponses ?** R. Trois
leviers : (1) **température 0** → réponses déterministes et factuelles ; (2)
**garde-fou** anti-hallucination (repli si l'info n'est pas dans le contexte) ;
(3) **moteur de règles déterministe** pour la recommandation, ce qui rend les
scénarios de démo reproductibles. J'ai aussi des **tests** (`tests/`, ex.
`test_recommendation.py`) qui figent le comportement du moteur de règles.

**Q13. (Embedding) Comment basculez-vous le modèle d'embedding sans réécrire le
code ?** R. Une variable `EMBEDDING_PROVIDER` (`huggingface` ou `voyage`).
`_build_embeddings()` instancie le bon backend, avec import paresseux du SDK
concerné. ⚠️ Changer de modèle d'embedding **oblige à ré-ingérer** la base
(`--force`), car les vecteurs doivent être produits par le même modèle des deux
côtés.

**Q14. (Chunking) Un chunk peut-il perdre son contexte (ex. "ce programme")
après découpage ?** R. Risque réel, atténué par deux choix : `strip_headers=False`
**garde le titre** de section dans le chunk, et chaque chunk hérite des
**métadonnées du frontmatter** (`title`, `category`). Donc même un petit chunk
sait de quel programme il parle.

**Q15. (Gestion d'erreurs / robustesse) Que se passe-t-il si Odoo tombe au
moment où un utilisateur laisse ses coordonnées ?** R. Le lead est **quand même
créé et renvoyé** avec un `id` local et `odoo_status = "odoo_unavailable"`
(dégradation gracieuse, `try/except` autour de `sync_lead`). L'équipe pourra le
re-synchroniser. **Aucun prospect n'est perdu** à cause d'une panne externe.

---

# PARTIE 6 — Démo, forces, faiblesses, perspectives

## Scénario de démonstration de 5 minutes

**Objectif :** montrer le multilingue, le RAG anti-hallucination, la conversation
en 3 phases, la recommandation déterministe et la création du lead.

1. **(30 s) Question factuelle en français.**
   - Utilisateur : *« C'est quoi le programme Lalla Home ? »*
   - Attendu : une réponse **fidèle à la doc** (autonomisation des femmes,
     formation métier, digitalisation, statut juridique), avec la **source**
     citée. Souligner : aucune info inventée.

2. **(30 s) Garde-fou anti-hallucination.**
   - Utilisateur : *« Quel est le budget marketing de Station A en 2027 ? »*
   - Attendu : *« Je n'ai pas cette information, contactez-nous au 0630360322 »*.
     Point clé : le modèle **refuse d'inventer**.

3. **(45 s) Question en darija (cross-lingue).**
   - Utilisateur : *« bghit nbda mashrou3 dial khedma f dar, 3afak »*
     (je veux lancer une activité à la maison, s'il te plaît).
   - Attendu : réponse **en darija**, construite à partir de la doc française.
     Souligner : détection de langue + recherche cross-lingue grâce à e5.

4. **(2 min) Parcours conversationnel en 3 phases.**
   - Phase 1 : *« Je suis une femme au foyer, je fais de la pâtisserie chez
     moi. »* → ESTIA pose **une** question de relance, **sans** nommer de
     programme.
   - Quelques échanges plus tard (message 5), Phase 2 : ESTIA recommande
     **Lalla Home** avec une justification courte (déterministe via
     `infer_programme`).
   - Phase 3 : ESTIA demande **nom**, puis **téléphone**, puis **email**, un
     champ à la fois.

5. **(45 s) Création du lead + dashboard.**
   - Montrer la réponse `/lead` (id, `odoo_status`) et le **tableau de bord**
     des leads. Mentionner la **dégradation gracieuse** : couper Odoo et montrer
     que le lead est quand même accepté.

## Points forts techniques

- **Anti-hallucination robuste** : RAG + température 0 + repli localisé.
- **Vraiment multilingue** (FR / AR / darija), y compris cross-lingue, grâce à
  e5 et aux préfixes query/passage.
- **Recommandation déterministe et explicable** (règles prioritaires), cohérente
  entre `/chat`, `/profile` et Odoo (source de vérité unique).
- **Bascule dev/prod sans toucher au code** (2 variables d'env, imports
  paresseux).
- **Robustesse** : dégradation gracieuse sur Odoo, notifications et webhook ;
  gestion d'erreurs sans fuite d'information.
- **Architecture en couches** propre et portable (retriever isolé, config
  centralisée).

## Limites actuelles (honnêteté)

- **Overfit du PoC de fine-tuning des embeddings** : le proof-of-concept de
  fine-tuning a été entraîné sur trop peu de données et **surapprend** (overfit) ;
  il n'est pas représentatif en l'état, c'est une piste, pas un acquis.
- **Historique en mémoire** : `_SESSIONS` est un simple dict en RAM, **perdu au
  redémarrage** et non partagé entre instances (cf. Q8).
- **Détection darija heuristique** : basée sur des **listes de marqueurs**
  (واش, bghit...). Elle peut rater une phrase darija sans marqueur connu ou se
  tromper sur des cas limites. C'est pragmatique, pas un classifieur appris.
- **Pas de seuil de pertinence** sur le retrieval (volontaire, mais ça laisse
  passer des chunks peu pertinents dans le contexte).
- **Petite base de connaissances** (28 documents) : suffisante pour la démo,
  pas encore stress-testée à grande échelle.

## Perspectives d'amélioration concrètes

- **Persister l'historique** dans Redis (clé = `session_id`, TTL), pour la
  scalabilité multi-instances.
- **Détection de langue par modèle appris** (classifieur léger) au lieu des
  listes de marqueurs, pour une darija plus fiable.
- **Re-ranking** des chunks (ex. cross-encoder) après le retrieval pour affiner
  le top-5, et **calibrer un seuil** par langue grâce aux scores déjà loggés.
- **Évaluation systématique** : construire un jeu de questions/réponses de
  référence et mesurer le taux de bonnes réponses (et le taux de repli justifié).
- **Reprendre le fine-tuning des embeddings** avec assez de données réelles
  (et une vraie séparation train/test) pour corriger l'overfit.
- **File d'attente de re-synchronisation Odoo** : rejouer automatiquement les
  leads `odoo_unavailable` dès qu'Odoo revient.

---

*Fin du guide de formation ESTIA.*
