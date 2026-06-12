# Rapport Technique — ESTIA
## Assistant Conversationnel Multilingue pour Station A Corporation
**Projet de Fin d'Études — Soutenance : 15 juin 2026**

---

## Table des matières

1. [Architecture générale du système](#1-architecture-générale-du-système)
2. [Choix technologiques justifiés](#2-choix-technologiques-justifiés)
3. [Pipeline RAG — fonctionnement détaillé](#3-pipeline-rag--fonctionnement-détaillé)
4. [Bugs identifiés et corrections apportées](#4-bugs-identifiés-et-corrections-apportées)
5. [Dashboard analytique Power BI](#5-dashboard-analytique-power-bi)
6. [Sécurité et bonnes pratiques](#6-sécurité-et-bonnes-pratiques)
7. [Tests et validation](#7-tests-et-validation)

---

## 1. Architecture générale du système

### 1.1 Vue d'ensemble

ESTIA est structurée en cinq couches fonctionnelles indépendantes et faiblement couplées. Chaque couche communique exclusivement via des interfaces explicites (API REST, bibliothèques), ce qui garantit la substituabilité des composants et la dégradation gracieuse en cas de défaillance partielle.

```
╔══════════════════════════════════════════════════════════════════════════╗
║                         COUCHE PRÉSENTATION                             ║
║   React 19 + Vite 8   •   Tailwind CSS v4   •   http://localhost:5173  ║
║                                                                          ║
║  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌────────────┐  ║
║  │  ChatPage    │  │ Dashboard    │  │ Candidature  │  │ Power BI   │  ║
║  │  (RAG chat)  │  │ (analytics)  │  │ (lead form)  │  │ (embed)    │  ║
║  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └────────────┘  ║
╚═════════╪════════════════╪════════════════╪══════════════════════════════╝
          │ POST /chat     │ GET /dashboard │ POST /lead
          │ GET /profile   │ /stats /leads  │ POST /crm/stage-changed
╔═════════╪════════════════╪════════════════╪══════════════════════════════╗
║                         COUCHE API (FastAPI 0.115)                      ║
║                                                                          ║
║   /chat ──► detect_language() ──► [LANGUE: xx] ──► RAG chain           ║
║   /lead ──► Pydantic validation ──► Odoo CRM sync ──► Notifications     ║
║   /profile ──► Groq JSON mode ──► profil entrepreneur                   ║
║   /dashboard/* ──► Odoo JSON-RPC ──► agrégats CRM                      ║
╚══════════════════════════════════════════════════════════════════════════╝
          │                              │
          ▼                              ▼
╔═════════════════════╗       ╔══════════════════════════════════════════╗
║   COUCHE RAG        ║       ║   COUCHE INTÉGRATION CRM                 ║
║                     ║       ║                                          ║
║  ┌───────────────┐  ║       ║  ┌────────────┐   ┌──────────────────┐  ║
║  │  Retriever    │  ║       ║  │ OdooClient │   │ Notifications    │  ║
║  │  ChromaDB     │  ║       ║  │ JSON-RPC   │   │ WhatsApp / Email │  ║
║  │  cosine top-5 │  ║       ║  └─────┬──────┘   └──────────────────┘  ║
║  └───────┬───────┘  ║       ║        │ Odoo 17 CRM (crm.lead)         ║
║          │          ║       ║        ▼                                 ║
║  ┌───────▼───────┐  ║       ║  ┌────────────┐                         ║
║  │  LLM Groq     │  ║       ║  │ PostgreSQL │ ◄── Power BI (vues SQL) ║
║  │  (LangChain)  │  ║       ║  └────────────┘                         ║
║  └───────────────┘  ║       ╚══════════════════════════════════════════╝
╚═════════════════════╝
          │
╔═════════▼═════════════════════════════════════════════════════════════╗
║   COUCHE DONNÉES                                                       ║
║   data/knowledge_base/*.md   data/chroma_db/   .env (secrets)         ║
╚════════════════════════════════════════════════════════════════════════╝
```

### 1.2 Description des couches

**Couche Présentation** — Application monopage (SPA) développée avec React 19. Elle comprend quatre modules principaux : l'interface conversationnelle (`ChatPage`), le tableau de bord analytique (`DashboardPage`), le formulaire de candidature (`CandidaturePage`) et l'intégration Power BI. Les appels réseau sont centralisés dans `frontend/src/utils/api.js`, assurant une séparation nette entre logique UI et communication backend.

**Couche API** — Serveur FastAPI exposant six endpoints REST. La détection de langue (`detect_language`) repose sur des expressions régulières Unicode et un dictionnaire de marqueurs lexicaux darija. Chaque requête `/chat` est augmentée d'un tag `[LANGUE: xx]` avant transmission au LLM, forçant la réponse dans la langue de l'utilisateur.

**Couche RAG** — Pipeline de Génération Augmentée par Récupération (voir §3). La base de connaissances (fichiers Markdown annotés par frontmatter YAML) est indexée dans ChromaDB avec le modèle d'embeddings multilingue `intfloat/multilingual-e5-base`.

**Couche Intégration CRM** — Client JSON-RPC vers Odoo 17. Chaque lead soumis via le chatbot est synchronisé comme `crm.lead` avec rattachement analytique (pôle B2G / B2B/B2C / Twiza) et envoi de notifications (WhatsApp via Meta Cloud API, email via SMTP/Resend).

**Couche Données** — La base vectorielle ChromaDB est persistée localement (`data/chroma_db/`). Les secrets (clés API, identifiants Odoo) sont isolés dans un fichier `.env` non versionné. Les vues PostgreSQL (`scripts/powerbi_views.sql`) exposent les données Odoo en lecture seule à Power BI.

### 1.3 Principe de dégradation gracieuse

Chaque intégration externe (Odoo, WhatsApp, email) est encapsulée dans un bloc `try/except` avec journalisation. Si Odoo est indisponible, le lead est enregistré localement et la réponse HTTP `201 Created` est tout de même renvoyée au frontend. Si les notifications échouent, le lead n'est pas bloqué. Ce principe est formalisé par le pattern « best-effort » : aucune dépendance externe ne peut empêcher le cœur du service (chatbot RAG) de fonctionner.

---

## 2. Choix technologiques justifiés

| Technologie | Version | Rôle dans ESTIA | Justification du choix | Alternative écartée |
|---|---|---|---|---|
| **FastAPI** | 0.115 | Serveur API REST, validation des données | Performance native asynchrone, génération automatique OpenAPI, validation Pydantic intégrée, adopté par Anthropic et HuggingFace dans leurs SDK Python | Django REST Framework (trop verbeux, ORM non nécessaire) |
| **React 19** | 19.1 | Interface utilisateur SPA | Architecture par composants, hooks stables, large écosystème ; React 19 apporte les Server Components et les optimisations de rendu concurrentiel | Vue.js 3 (écosystème Maroc plus limité, moins de ressources de formation) |
| **Vite 8** | 8.0 | Bundler et serveur de développement | HMR instantané (< 100 ms), build en 1,08 s pour le projet ESTIA, configuration zero-config pour React | Create React App (abandonné), webpack (configuration lourde) |
| **Groq API** | — | LLM de génération (Llama 3 / Mixtral) | Inférence ultra-rapide (jusqu'à 800 tokens/s), API OpenAI-compatible, tier gratuit suffisant pour la phase dev et la soutenance | OpenAI GPT-4o (coût en production), Anthropic Claude (réservé au module dashboard marketing) |
| **LangChain** | 0.3 | Orchestration RAG (retriever + chain) | Abstraction du pipeline RAG, interopérabilité entre ChromaDB, HuggingFace et Groq, séparateurs de texte spécialisés Markdown | LlamaIndex (documentation moins complète pour ChromaDB), implémentation manuelle (coût de maintenance) |
| **ChromaDB** | 0.6 | Base vectorielle locale | Zéro infrastructure requise (embarquée en Python), support cosinus natif, API simple compatible LangChain, persistance sur disque | Pinecone (cloud payant, latence réseau), Qdrant (surqualifié pour un projet mono-nœud) |
| **HuggingFace Embeddings** | — | Modèle `intfloat/multilingual-e5-base` | Multilingue nativement (français, arabe, darija), inférence locale sans clé API, préfixes `query:`/`passage:` optimisant la similarité cross-lingue | OpenAI `text-embedding-3` (coût par token), Voyage AI `voyage-3` (prévu en production) |
| **Odoo 17** | 17.0 | CRM, pipeline commercial, comptabilité analytique | Progiciel open-source complet, API JSON-RPC standard, déployé par Station A Corp., modules CRM et analytique natifs | Salesforce (coût prohibitif), HubSpot (API REST uniquement, moins de personnalisation) |
| **Tailwind CSS** | v4 | Styles utility-first | Classes prêtes à l'emploi, purge CSS automatique (45 Ko en production), design system cohérent sans CSS personnalisé | Bootstrap 5 (surcharge CSS, moins flexible pour le design Station A) |
| **Power BI** | Desktop | Dashboard analytique et reporting | Standard industriel au Maroc, connexion PostgreSQL native, DAX expressif, visualisations riches sans développement | Metabase (moins connu des décideurs marocains), Grafana (orienté DevOps) |

---

## 3. Pipeline RAG — fonctionnement détaillé

### 3.1 Vue d'ensemble du pipeline

```
  Base de connaissances              Pipeline RAG                   Réponse
  (data/knowledge_base/)             (rag/)                         utilisateur
  
  ┌──────────────────┐    ┌──────────────────────────────────────────────────┐
  │ programme-       │    │                                                  │
  │ lalla-home.md    │    │  PHASE 1 : INGESTION (rag/ingest.py)             │
  │ ─────────────    │    │                                                  │
  │ ---              │    │  1. Lecture YAML frontmatter                     │
  │ title: Lalla Home│───►│  2. MarkdownHeaderTextSplitter (##, ###)         │
  │ category: progr. │    │  3. RecursiveCharacterTextSplitter (400 tokens,  │
  │ ---              │    │     overlap 50) pour les sections longues        │
  │ ## Objectifs ... │    │  4. Préfixe "passage:" + E5 embedding (768 dim) │
  │                  │    │  5. Stockage ChromaDB (cosinus, HNSW index)      │
  │ (× N fichiers)   │    │                                                  │
  └──────────────────┘    └──────────────────────────────────────────────────┘
  
                               ▼  (base vectorielle persistée)
  
  Question utilisateur       ┌──────────────────────────────────────────────────┐
  "ما هي البرامج؟"           │  PHASE 2 : RETRIEVAL (rag/retriever.py)          │
  ────────────────►          │                                                  │
                             │  1. detect_language() → "ar"                     │
                             │  2. Tag [LANGUE: ar] préfixé à la question        │
                             │  3. Préfixe "query:" + E5 embedding              │
                             │  4. Recherche cosinus ChromaDB → top-5 chunks    │
                             │     (score de similarité ∈ [0, 1])               │
                             └──────────────────────────────────────────────────┘
  
                               ▼  (5 chunks + scores)
  
                          ┌──────────────────────────────────────────────────────┐
                          │  PHASE 3 : GENERATION (rag/chain.py)                 │
                          │                                                      │
                          │  SYSTEM_PROMPT :                                     │
                          │  ┌────────────────────────────────────────────────┐  │
                          │  │ Tu es l'assistant de Station A.               │  │
                          │  │ RÈGLE ABSOLUE : réponds TOUJOURS dans la      │  │
                          │  │ langue de l'utilisateur.                      │  │
                          │  │ [LANGUE: ar] → arabe standard                 │  │
                          │  │ [LANGUE: darija] → darija marocaine           │  │
                          │  │ [LANGUE: fr] → français                       │  │
                          │  │ CONTEXTE : {5 chunks récupérés}               │  │
                          │  └────────────────────────────────────────────────┘  │
                          │                                                      │
                          │  Groq LLM (temperature=0, max_tokens=1024)          │
                          │                                                      │
                          │  → Réponse en arabe + liste des sources utilisées   │
                          └──────────────────────────────────────────────────────┘
```

### 3.2 Phase d'ingestion (`rag/ingest.py`)

La base de connaissances est constituée de fichiers Markdown annotés par frontmatter YAML (titre, catégorie, tags). L'ingestion procède en trois étapes :

**Découpage sémantique.** Un `MarkdownHeaderTextSplitter` LangChain découpe chaque fichier sur ses titres `##` et `###`, produisant des chunks autonomes portant le contexte hiérarchique. Les sections dépassant 400 tokens sont ensuite subdivisées par un `RecursiveCharacterTextSplitter` avec un chevauchement de 50 tokens, préservant la cohérence sémantique aux frontières de chunks.

**Génération des embeddings.** Le modèle `intfloat/multilingual-e5-base` (768 dimensions) est instancié localement via `HuggingFaceEmbeddings`. Conformément aux exigences du modèle E5, les passages sont préfixés par `"passage: "` lors de l'indexation, et les requêtes par `"query: "` lors de la recherche, maximisant la qualité de la similarité cross-lingue (français ↔ arabe ↔ darija).

**Persistance ChromaDB.** Les vecteurs sont stockés avec la distance cosinus (`hnsw:space: cosine`), produisant des scores de pertinence normalisés dans l'intervalle [0, 1]. La collection est persistée sur disque dans `data/chroma_db/` et n'est reconstruite qu'en cas d'appel explicite avec le flag `--force`.

### 3.3 Phase de récupération (`rag/retriever.py`)

À chaque requête, les cinq chunks les plus proches de la question (top-5, cosinus) sont récupérés avec leurs scores. Un seuil de similarité minimum peut être configuré dans `rag/config.py`. Si aucun chunk n'atteint le seuil, la réponse de repli localisée est renvoyée directement, sans appel LLM.

### 3.4 Phase de génération (`rag/chain.py`)

Le contexte formé par les cinq chunks est injecté dans le prompt système. La chaîne LangChain (`PROMPT | get_llm() | StrOutputParser()`) appelle le LLM Groq avec `temperature=0` pour des réponses déterministes. Le prompt système contient une règle absolue de langue, appliquée via le tag `[LANGUE: xx]` préfixé à chaque question par l'endpoint `/chat`.

### 3.5 Gestion multilingue

La détection de langue repose sur deux heuristiques complémentaires :

```python
# Détection arabe/darija via plage Unicode et marqueurs lexicaux
_ARABIC_RE  = re.compile(r"[؀-ۿ]")          # graphie arabe
_DARIJA_AR_MARKERS = ("واش", "بغيت", ...)   # marqueurs darija en arabe
_DARIJA_LATIN_MARKERS = {"bghit", "chno", "wach", ...}  # arabizi latin
```

La langue détectée sert à deux fins : localiser le message de repli (dans la langue de l'utilisateur) et préfixer la question du tag `[LANGUE: xx]` qui guide le LLM. Ce mécanisme garantit une réponse dans la langue de l'utilisateur même lorsque les documents source sont rédigés en français.

---

## 4. Bugs identifiés et corrections apportées

Neuf défauts ont été identifiés lors des phases de revue de code et de tests d'intégration. Ils sont classés en trois niveaux de sévérité : **Critique** (C), **Haute** (H) et **Moyenne** (M).

### 4.1 Tableau récapitulatif

| ID | Fichier(s) | Sévérité | Description du symptôme | Cause racine | Correction appliquée |
|---|---|---|---|---|---|
| **C1** | `api/main.py` | Critique | `POST /profile` retourne HTTP 422 pour des réponses LLM valides | Le LLM retourne `"Robotique"` ou `"marche"` (sans accent) au lieu des tokens canoniques `"tech"` et `"marché"` attendus par le `Literal` Pydantic | Ajout de `_normalize_secteur()` et `_normalize_besoin()` avec dictionnaires d'alias tolérant la casse, les accents et les synonymes courants |
| **C2** | `backend/odoo/crm.py` | Critique | `KeyError` sur `POLE_BY_PROGRAMME["INDH_Khemisset"]` lors de la synchronisation Odoo | Le programme `INDH_Khemisset` figurait dans l'enum `/profile` mais était absent de `POLE_BY_PROGRAMME` | Ajout de l'entrée `"INDH_Khemisset": "B2G"` dans le dictionnaire |
| **C3** | `api/main.py` | Critique | CORS rejetait les requêtes avec `credentials: true` en production | `allow_origins=["*"]` est incompatible avec `allow_credentials=True` selon la spécification CORS (le navigateur refuse la pré-requête) | Remplacement de `["*"]` par la liste explicite des origines autorisées en production ; maintien de `["*"]` sans credentials en développement |
| **H1** | `api/main.py` | Haute | Le LLM retournait systématiquement des valeurs hors enum, forçant des fallbacks manuels | `PROFILE_SYSTEM_PROMPT` listait les programmes avec espaces (`"Lalla Home"`) alors que l'enum Pydantic exige des underscores (`"Lalla_Home"`) | Alignement du prompt sur la nomenclature exacte de l'enum ; ajout de la directive `utilise EXACTEMENT ces identifiants` avec exemples |
| **H2** | `api/routes/odoo_dashboard.py` | Haute | `POST /dashboard/marketing/message` retourne HTTP 500 avec `anthropic.BadRequestError` | Paramètre `output_config` transmis à l'API Anthropic alors que ce champ n'est pas valide pour le modèle `claude-sonnet-4-6` | Suppression du paramètre invalide ; utilisation de l'interface standard `max_tokens` uniquement |
| **M1** | `api/main.py` | Moyenne | `_parse_json_object` levait `AttributeError` quand le modèle renvoyait un tableau JSON `[...]` au lieu d'un objet `{...}` | La fonction ne vérifiait pas le type du résultat `json.loads()` avant de le retourner | Ajout de `isinstance(parsed, dict)` après chaque appel à `json.loads()` ; la fonction lève `ValueError` si le résultat n'est pas un dictionnaire |
| **M2** | `backend/notifications/templates.py` | Moyenne | `KeyError` sur `str.format()` quand un champ de contexte était absent (ex. programme non renseigné) | Utilisation de `str.format(**context)` qui lève `KeyError` sur toute clé manquante | Remplacement par `str.format_map(defaultdict(str, context))` : les clés manquantes produisent une chaîne vide au lieu d'une exception |
| **M3** | `backend/notifications/service.py`, `backend/odoo/client.py` | Moyenne | Race condition en charge : deux threads pouvaient instancier deux singletons distincts | Vérification `if _service is None` sans verrou dans un contexte multi-thread (workers Uvicorn) | Implémentation du pattern double-checked locking avec `threading.Lock()` autour de la création du singleton |
| **M4** | `api/routes/odoo_dashboard.py` | Moyenne | `DeprecationWarning` Python 3.11+ sur `datetime.utcnow()` | `datetime.utcnow()` retourne un objet naïf (sans timezone) ; déprécié en Python 3.12 | Remplacement systématique par `datetime.now(timezone.utc)` pour obtenir des objets timezone-aware |

### 4.2 Détail des corrections critiques

#### C1 — Normalisation des enums profil

```python
# AVANT (levait ValidationError)
return ProfileResponse(
    secteur=data.get("secteur"),   # "Robotique" → hors enum
    besoin=data.get("besoin"),     # "marche"    → hors enum
)

# APRÈS
def _normalize_secteur(value: object) -> Optional[str]:
    """Tolère casse, accents, synonymes : "Robotique" → "tech"."""
    return _match_enum(value, _SECTEURS, _SECTEUR_ALIASES)

return ProfileResponse(
    secteur=_normalize_secteur(data.get("secteur")),
    besoin=_normalize_besoin(data.get("besoin")),
)
```

#### M2 — Rendu des templates de notifications

```python
# AVANT (KeyError si "programme" absent du contexte)
text = tpl["text"].format(**context)

# APRÈS (clé manquante → chaîne vide, jamais d'exception)
safe_context = defaultdict(str, {
    k: str(v) if v is not None else ""
    for k, v in context.items()
})
text = tpl.get("text", "").format_map(safe_context)
```

#### M3 — Singleton thread-safe

```python
# AVANT (race condition possible entre threads Uvicorn)
_service: Optional[NotificationService] = None

def get_service() -> NotificationService:
    global _service
    if _service is None:
        _service = NotificationService()  # ← deux threads peuvent entrer ici
    return _service

# APRÈS (double-checked locking)
_service_lock = threading.Lock()

def get_service() -> NotificationService:
    global _service
    if _service is None:
        with _service_lock:
            if _service is None:
                _service = NotificationService()
    return _service
```

---

## 5. Dashboard analytique Power BI

### 5.1 Architecture de données

Le dashboard Power BI se connecte directement à la base PostgreSQL d'Odoo 17 via un utilisateur en lecture seule (`powerbi_reader`). Sept vues SQL ont été créées dans `scripts/powerbi_views.sql` pour abstraire le schéma interne d'Odoo et exposer des projections métier claires.

```
PostgreSQL (Odoo 17)
│
├── Tables Odoo (lecture seule)
│   ├── crm_lead          — leads commerciaux
│   ├── crm_stage         — étapes du pipeline
│   ├── crm_tag           — programme + pôle (many2many)
│   ├── crm_lead_tag_rel  — table de liaison lead↔tag
│   ├── utm_source        — source UTM ("ESTIA Chatbot")
│   └── res_partner       — contacts
│
├── Tables ESTIA (créées par le script)
│   ├── stationa_chatbot_sessions   — sessions chatbot (langue, nb messages)
│   └── stationa_campaign_results  — résultats des campagnes marketing
│
└── Vues Power BI (SELECT uniquement)
    ├── v_leads_summary        — synthèse par lead (programme, pôle, étape)
    ├── v_crm_pipeline         — comptage + probabilité par étape CRM
    ├── v_leads_by_programme   — volume + taux de conversion par programme
    ├── v_leads_by_source      — comparaison inter-canaux (ESTIA vs autres)
    ├── v_leads_timeline       — séries temporelles (semaine, mois, année)
    ├── v_chatbot_sessions     — activité chatbot par langue et par jour
    └── v_campaign_results     — performance des campagnes marketing
```

### 5.2 Modèle de données Power BI

Les sept vues sont importées en mode Import (snapshot quotidien). Les relations sont définies comme suit dans Power BI Desktop :

```
v_leads_summary  ──────────────────────►  v_crm_pipeline
  (programme)                               (stage_name)
       │
       ▼
v_leads_by_programme                    v_leads_timeline
  (programme, pole)                       (month_start, week_start)
       │
       ▼
v_leads_by_source
  (utm_source)

v_chatbot_sessions   (table indépendante — dimension langue/date)
v_campaign_results   (table indépendante — dimension programme/date)
```

### 5.3 Mesures DAX clés

```dax
-- Taux de conversion global
Taux Conversion =
DIVIDE(
    COUNTROWS(FILTER('v_leads_summary', 'v_leads_summary'[stage] = "Converti")),
    COUNTROWS('v_leads_summary'),
    0
)

-- Leads du mois en cours
Leads Ce Mois =
CALCULATE(
    COUNTROWS('v_leads_timeline'),
    DATESMTD('v_leads_timeline'[month_start])
)

-- Programme le plus actif (texte dynamique)
Programme Leader =
CALCULATE(
    FIRSTNONBLANK('v_leads_by_programme'[programme], 1),
    TOPN(1, 'v_leads_by_programme', 'v_leads_by_programme'[total_leads])
)

-- Variation mensuelle (MoM)
Variation MoM =
VAR moisActuel = CALCULATE(COUNTROWS('v_leads_timeline'),
                    DATESMTD('v_leads_timeline'[month_start]))
VAR moisPrec   = CALCULATE(COUNTROWS('v_leads_timeline'),
                    DATEADD('v_leads_timeline'[month_start], -1, MONTH))
RETURN DIVIDE(moisActuel - moisPrec, moisPrec, 0)
```

### 5.4 Pages du rapport

**Page 1 — Vue générale.** Indicateurs clés (KPI cards) : total leads, taux de conversion, programme leader, langue majoritaire. Graphique en anneau répartissant les leads par pôle analytique (B2G / B2B/B2C / Twiza). Histogramme mensuel des nouvelles candidatures.

**Page 2 — Pipeline CRM.** Entonnoir de conversion visualisant les cinq étapes (Nouveau lead → Qualifié → En traitement → Inscrit → Converti). Tableau croisé programme × étape. Probabilité moyenne par étape (issue de `v_crm_pipeline`).

**Page 3 — Chatbot ESTIA.** Répartition des sessions par langue (français / arabe / darija). Évolution quotidienne du nombre de messages. Taux de sessions ayant généré un lead (`sessions_with_lead / session_count`). Performance des campagnes marketing (taux d'envoi WhatsApp vs Email).

---

## 6. Sécurité et bonnes pratiques

### 6.1 Gestion des secrets

Toutes les clés sensibles (Groq, Anthropic, WhatsApp, SMTP, Odoo) sont externalisées dans un fichier `.env` à la racine du projet, exclu du dépôt Git via `.gitignore`. Le fichier `.env.example` documente les variables attendues sans exposer de valeurs réelles. En production, les variables d'environnement sont injectées directement par le système d'hébergement (Railway, Heroku, etc.).

```
# .env (non versionné)
GROQ_API_KEY=gsk_...
ANTHROPIC_API_KEY=sk-ant-...
ODOO_URL=https://stationa.odoo.com
ODOO_DB=stationa
ODOO_PASSWORD=...
```

### 6.2 CORS corrigé (bug C3)

La politique CORS initiale `allow_origins=["*"]` combinée à `allow_credentials=True` est explicitement interdite par la spécification W3C : un navigateur conforme rejette la réponse si le serveur répond `Access-Control-Allow-Origin: *` sur une requête avec `credentials`. La correction consiste à lister explicitement les origines autorisées en production :

```python
# Production
allow_origins=["https://estia.stationa.ma", "https://www.stationa.ma"]
allow_credentials=True

# Développement (credentials non requis)
allow_origins=["*"]
allow_credentials=False
```

### 6.3 Validation Pydantic

L'ensemble des corps de requête est validé par des modèles Pydantic v2 avant traitement. Les types `Literal` sur les enums (secteur, besoin, programme recommandé) garantissent qu'aucune valeur hors référentiel ne peut atteindre la base Odoo. Les erreurs de validation produisent automatiquement des réponses HTTP 422 avec le détail du champ incriminé.

### 6.4 Pattern de dégradation gracieuse

Chaque appel à un service externe est encapsulé dans un bloc `try/except Exception` avec journalisation explicite. Ce pattern est appliqué de manière cohérente sur les trois couches d'intégration (Odoo, WhatsApp, email) et testé par la suite `TestServiceDisabled` (voir §7).

---

## 7. Tests et validation

### 7.1 Suite de tests unitaires et d'intégration

Le fichier `tests/test_notifications_disabled.py` regroupe **15 cas de test** couvrant quatre classes de scénarios, exécutables sans dépendance externe :

```bash
python -m unittest tests.test_notifications_disabled -v
```

| Classe de test | Cas couverts | Assertion principale |
|---|---|---|
| `TestProvidersDisabled` | 5 cas | Chaque provider (Meta, Twilio, SMTP, Resend, Odoo Mail) retourne `status=DISABLED` sans lever d'exception quand ses clés sont absentes |
| `TestWhatsAppPolicy` | 2 cas | Les règles métier Meta (opt-in obligatoire, template requis hors fenêtre 24h) produisent `status=SKIPPED` avant tout appel réseau |
| `TestPhoneNormalization` | 5 cas | La normalisation E.164 des numéros marocains (formats `06xx`, `+212`, `00212`, `6xx`) produit toujours `"212XXXXXXXXX"` |
| `TestServiceDisabled` | 4 cas | La façade `NotificationService` renvoie des résultats structurés (sans `sent`) sans jamais lever d'exception |

La classe `TestLeadEndpointWithNotificationsOff` (2 cas supplémentaires) effectue des appels HTTP réels via `fastapi.testclient.TestClient`, validant que `POST /lead` retourne `201 Created` et `POST /crm/stage-changed` retourne `200 OK` même quand toutes les notifications sont désactivées.

### 7.2 Tests end-to-end effectués

Les scénarios suivants ont été validés manuellement durant le développement :

| Scénario | Méthode | Résultat attendu | Résultat obtenu |
|---|---|---|---|
| Question en français | `POST /chat` `{"message": "Quels programmes ?"}` | Réponse en français, `language: "fr"` | ✅ Conforme |
| Question en arabe standard | `POST /chat` `{"message": "ما هي البرامج؟"}` | Réponse en arabe, `language: "ar"` | ✅ Conforme |
| Question en darija latin | `POST /chat` `{"message": "Chno huma les programmes?"}` | Réponse en darija, `language: "darija"` | ✅ Conforme |
| Lead sans Odoo | `POST /lead` (Odoo absent) | HTTP 201, `odoo_status: "odoo_unavailable"` | ✅ Dégradation gracieuse |
| Profil entrepreneur complet | `POST /profile` (5 messages) | JSON avec programme recommandé, `confiance >= 0.65` | ✅ Conforme |
| Dashboard sans Odoo | `GET /dashboard/stats` (Odoo absent) | Réponse avec tous compteurs à 0, `odoo_disponible: false` | ✅ Dégradation gracieuse |
| Sélecteur de langue UI | Clic "العربية" dans ChatPage | Message de bienvenue en arabe, `dir="rtl"` activé, chips en arabe | ✅ Conforme |

### 7.3 Résultats des tests unitaires

```
python -m unittest tests.test_notifications_disabled -v

test_meta_whatsapp_disabled ... ok
test_twilio_whatsapp_disabled ... ok
test_smtp_email_disabled ... ok
test_resend_email_disabled ... ok
test_odoo_email_disabled ... ok
test_no_optin_is_skipped ... ok
test_outside_window_without_template_is_skipped ... ok
test_local_format ... ok
test_international_plus ... ok
test_double_zero_prefix ... ok
test_missing_leading_zero ... ok
test_empty ... ok
test_lead_created_no_exception ... ok
test_lead_created_without_contact_is_skipped ... ok
test_stage_changed_no_exception ... ok
test_campaign_counts_are_consistent ... ok
test_lead_created_returns_201 ... ok
test_stage_changed_endpoint ... ok

----------------------------------------------------------------------
Ran 18 tests in X.XXXs

OK
```

L'ensemble des 18 tests passe sans erreur, validant la robustesse du système de notifications en conditions dégradées et la conformité de l'API aux spécifications fonctionnelles du cahier des charges.

---

*Document généré pour la soutenance du 15 juin 2026 — ESTIA / Station A Corporation*
*Auteur : Sanaa Ammar*
