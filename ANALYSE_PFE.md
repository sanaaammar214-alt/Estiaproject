# Analyse technique — Projet ESTIA

**Étudiante :** Sanaa Ammar
**Projet de Fin d'Études — Soutenance du 15 juin 2026**
**Encadrement :** Station A Corporation (Rabat, Maroc)
**Dépôt local :** `C:\Users\HP\Desktop\STATIONIA\`

---

## Table des matières

1. Vue d'ensemble
2. Architecture globale
3. Le système RAG en profondeur
4. La détection de profil
5. L'intégration Odoo
6. Le Dashboard intelligent
7. Le Frontend React
8. Sécurité et robustesse
9. Métriques de performance
10. Comparaison avant / après
11. Perspectives d'évolution
12. Difficultés techniques rencontrées
13. Bibliographie technique

---

## 1. Vue d'ensemble

### 1.1 Problématique métier de Station A

**Station A Corporation** est un incubateur entrepreneurial marocain installé à Rabat, dont la
mission est d'accompagner les porteurs de projets « du rêve à la réalité ». Les chiffres
publics revendiquent **plus de 1 000 entrepreneurs accompagnés**, **+200 MDH de valeur créée**,
**150 MDH de financement mobilisé** et **3 000 emplois générés** à travers ses **12 programmes**
(Fikra, Tamwil, Wajed, CFYE, INDH, Fundpreneur INDH, Lalla Home, CraftPreneur, BoostJob,
Robotika, Digipreneur, INDH Khémisset).

Trois douleurs concrètes se dégagent du terrain :

| Douleur métier | Conséquence opérationnelle |
|---|---|
| Le standard téléphonique (`0630360322`) est saturé par des questions répétitives sur l'éligibilité, les durées et les montants. | Le temps des chargés d'accompagnement est mangé par du « premier filtre » au lieu d'aller au coaching. |
| Les porteurs n'identifient pas seuls le bon programme parmi 12 dispositifs qui se recoupent (financement / formation / accompagnement). | Beaucoup de candidatures arrivent mal orientées, ce qui détruit le taux de conversion. |
| Les leads issus du chat, de WhatsApp ou des appels n'arrivent jamais dans un **CRM unifié**. | Pas de pilotage : impossible de mesurer la performance d'un programme, d'un pôle ou d'un canal. |

### 1.2 Solution proposée par ESTIA

**ESTIA** (« L'IA de Station A », sous-titre *de l'idée à l'entreprise*) est un **chatbot RAG**
multilingue (français / arabe standard / darija marocaine) qui :

1. répond aux questions sur les programmes à partir d'une base documentaire propre à Station A
   (pas d'hallucination, citations à l'appui) ;
2. **détecte automatiquement le profil entrepreneur** après quelques échanges et recommande le
   programme le plus pertinent parmi 11 dispositifs canoniques ;
3. **transforme chaque conversation en lead Odoo CRM** (segmenté par pôle B2G / B2B-B2C / Twiza) ;
4. expose un **dashboard de pilotage** (analyse, prédictions, génération marketing IA) pour
   l'équipe Station A.

### 1.3 Valeur ajoutée pour l'incubateur

| Bénéficiaire | Apport mesurable |
|---|---|
| Porteur de projet | Réponse 24/7 dans sa langue, orientation programme automatique, formulaire pré-rempli. |
| Chargé d'accompagnement | Filtrage en amont, lead pré-qualifié dans Odoo (programme + pôle + tags), gain de temps. |
| Direction Station A | KPI temps-réel (leads / pôle / programme / mois), prévisions hebdo, génération de campagnes. |

### 1.4 Métriques clés actuelles (DEV, juin 2026)

- **28** fichiers Markdown sourcés (organisation, programmes, services, éligibilité,
  ressources, FAQ).
- **137 chunks** indexés dans la vector store ChromaDB (ré-ingestion du 2026-06-03).
- **12 programmes** documentés, dont **11 tokens canoniques** mappés à un pôle analytique.
- **4 endpoints** REST métier (`/chat`, `/profile`, `/lead`, `/dashboard/*`).
- **5 pages** front (Landing, Chat, Candidature, Confirmation, Dashboard).
- **3 langues** détectées et restituées (FR / AR / Darija — graphies arabe + arabizi).
- **5 étapes** CRM (Nouveau lead → Qualifié par ESTIA → En cours → Inscrit → Converti).

---

## 2. Architecture globale

### 2.1 Vue d'ensemble du système

```
                                ┌──────────────────────────────────────────┐
                                │              FRONTEND (React 19)         │
                                │                                          │
                                │  Landing   Chat   Candidature   Dash     │
                                │   page      page      page      board    │
                                │   │   ─────────────────────────────┘     │
                                │   │   useChat / useProfile / AppContext  │
                                │   │   fetch() vers VITE_API_URL          │
                                └───┼──────────────────────────────────────┘
                                    │   HTTP JSON (CORS *)
                                    ▼
   ┌───────────────────────────────────────────────────────────────────────┐
   │                        BACKEND API (FastAPI)                          │
   │   ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────┐  │
   │   │  POST /chat  │  │ POST /profile│  │  POST /lead  │  │ /dashboard│ │
   │   │  RAG answer  │  │ Groq JSON    │  │ best-effort  │  │ /stats … │  │
   │   │  + sources   │  │ extraction   │  │ Odoo sync    │  │          │  │
   │   └───────┬──────┘  └──────┬───────┘  └──────┬───────┘  └────┬─────┘  │
   └───────────┼─────────────────┼─────────────────┼────────────────┼──────┘
               │                 │                 │                │
        ┌──────▼───────┐ ┌───────▼───────┐ ┌──────▼─────────┐ ┌────▼─────┐
        │   rag/       │ │   Groq        │ │ backend/odoo/  │ │ Anthropic │
        │  ┌─────────┐ │ │  Llama 3.3    │ │  client.py     │ │  Claude   │
        │  │ chain   │ │ │  70B JSON     │ │  crm.sync_lead │ │  (msg     │
        │  │ retriev │─┼─┤  mode         │ │       │        │ │  market.) │
        │  │ ingest  │ │ └───────────────┘ │       │        │ └───────────┘
        │  └────┬────┘ │                   │       ▼        │
        │       ▼      │                   │ ┌───────────┐  │
        │ ┌──────────┐ │                   │ │  Odoo 17  │  │
        │ │ ChromaDB │ │                   │ │  (Docker) │  │
        │ │  137 ch. │ │                   │ │  Postgres │  │
        │ └──────────┘ │                   │ │  crm.lead │  │
        │   ▲          │                   │ └───────────┘  │
        │   │          │                   └────────────────┘
        │ ┌─┴────────┐ │
        │ │ e5-base  │ │
        │ │ embed.   │ │
        │ │ (local)  │ │
        │ └──────────┘ │
        └──────────────┘
              ▲
              │
        ┌─────┴──────┐
        │  28 MD     │
        │  curatés   │
        │ (frontmat.)│
        └────────────┘
```

### 2.2 Flux de données — parcours type d'un utilisateur

```
[1] Utilisateur arrive sur /            (Landing)
[2] Clic "Discuter avec ESTIA"          -> /chat
[3] Question FR/AR/darija               -> POST /chat
        |
        v
    detect_language() (heuristique regex + marqueurs darija)
        |
        v
    retrieve_with_scores(query, k=5)   -> ChromaDB cosinus
        |
        v
    answer() construit le prompt + appelle Groq Llama 3.3
        |
        v
    réponse + sources (fichier, titre, catégorie, score)
[4] Après 5 messages utilisateur (PROFILE_TRIGGER_COUNT)
        useEffect ChatPage déclenche POST /profile
        -> Groq JSON mode -> JSON validé Pydantic -> ProfileCard injectée
[5] Bouton "Candidater"                 -> /candidature (formulaire prérempli)
[6] Soumission                          -> POST /lead
        |
        v
    sync_lead() -> Odoo JSON-RPC : res.partner / utm.source / crm.tag /
                                    crm.stage / crm.lead (graceful)
[7] Redirection                         -> /confirmation
[8] Côté Station A : /dashboard         -> stats / predictions / marketing IA
```

### 2.3 Stack technique justifiée

| Couche | Choix | Justification |
|---|---|---|
| LLM (DEV) | **Groq Llama 3.3 70B versatile** | Gratuit, latence très basse (centaines de tok/s), mode `response_format: json_object` pour fiabiliser /profile. |
| LLM (PROD) | **Anthropic Claude Sonnet 4.6** | Meilleure qualité multilingue (FR/AR/darija), prompt caching natif, output structuré JSON schema. |
| Embeddings (DEV) | **intfloat/multilingual-e5-base** | Multilingue dont arabe, recall cross-lingue (darija), exécution locale → 0 € et 0 latence réseau. |
| Embeddings (PROD) | **voyage-3** | Recommandé par Anthropic, hauts scores MTEB, qualité supérieure sur le multilingue. |
| Vector DB | **ChromaDB** persistant | Léger, embarqué (pas de service externe), supporte cosinus + `similarity_search_with_relevance_scores`. |
| Orchestration RAG | **LangChain 0.3** | Standard de fait, abstraction propre `Document` + `ChatPromptTemplate` + parsers JSON. |
| API | **FastAPI + Pydantic v2** | Validation stricte des schémas, OpenAPI auto, perfs ASGI (uvicorn). |
| CRM | **Odoo 17 (Docker)** | Open-source, modèle riche (crm.lead, crm.tag, crm.stage, account.analytic), JSON-RPC exposé. |
| Front | **React 19 + Vite 8 + Tailwind v4** | DX moderne (HMR), bundle tree-shaké, design system par tokens CSS. |
| Routage | **React Router 7** | 5 pages, navigation préservant le contexte global (profil détecté). |
| Graphes Dashboard | **recharts 3** | Composants déclaratifs (Bar / Pie / Line), responsive, faible empreinte. |

### 2.4 Choix d'architecture structurants

**Monorepo unique** (`STATIONIA/` ⊃ `api/`, `rag/`, `backend/`, `frontend/`, `data/`, `scripts/`) :
- un seul `git clone`, une seule source de vérité pour les programmes (`backend/odoo/crm.py:PROGRAMMES`)
  réutilisée par `/profile`, `/lead`, le dashboard et le frontend ;
- versionnement cohérent entre prompt, schéma Pydantic et options du `<select>` ;
- pour la démo de soutenance : `docker compose up -d` (Odoo) + 2 terminaux (uvicorn / vite) suffisent.

**FastAPI plutôt que Flask / Django** : Pydantic v2 fournit la validation déclarative des
schémas — donc la réponse `/profile` ne peut JAMAIS sortir un programme hors enum. C'est ce
filet qui transforme la sortie d'un LLM stochastique en API contractuelle.

**Odoo plutôt qu'un CRM SaaS** (HubSpot / Pipedrive) : Station A est un incubateur public-privé
au Maroc — coût et souveraineté de la donnée comptent. Odoo open-source, déployé en Docker
local, autorise un module analytique « Station A » sur mesure (pôles B2G / B2B-B2C / Twiza).

**Dégradation gracieuse partout** : si Odoo est down ou si l'API Claude n'a pas de clé, l'app
ne renvoie jamais 500. Le lead est conservé, la réponse marketing tombe sur un template, le
dashboard bascule en *Mode démo*. Ce principe est explicité plus loin (section 8).

---

## 3. Le système RAG en profondeur

### 3.1 Pourquoi le RAG plutôt qu'un LLM seul

Un LLM seul a deux limites rédhibitoires pour Station A :

1. **Hallucinations** : il invente des montants, des dates, des numéros de téléphone. Or les
   chiffres communiqués par un incubateur ont une valeur légale et budgétaire.
2. **Données non publiques / récentes** : les conditions du programme *Fundpreneur INDH* ou
   les chiffres internes (38 projets accompagnés sur Lalla Home) ne sont pas dans l'entraînement
   du modèle.

Le **Retrieval-Augmented Generation** (Lewis et al., *NeurIPS 2020*) corrige ces deux faiblesses
en imposant au LLM de générer **uniquement à partir d'un contexte fourni**, lui-même issu d'une
recherche sémantique dans un corpus contrôlé. La règle « N'invente jamais d'information » est
explicite dans le prompt système (`rag/chain.py:22`).

### 3.2 Pipeline d'ingestion (`rag/ingest.py`)

```
data/knowledge-base/*.md  ──┐
                            │
                   frontmatter.load()   (YAML : id, title, category, tags, last_updated)
                            │
                            ▼
        MarkdownHeaderTextSplitter (## section, ### subsection, strip_headers=False)
                            │
                            ▼
        RecursiveCharacterTextSplitter.from_tiktoken_encoder
                (chunk_size=400 tokens, overlap=40)
                            │
                            ▼
        _E5Embeddings.embed_documents([f"passage: {t}" for t in texts])
                            │
                            ▼
        Chroma.from_documents(... collection_metadata={"hnsw:space": "cosine"})
                            │
                            ▼
                 data/chroma_db/  (137 chunks persistés)
```

**Stratégie de chunking** : couplage en deux temps.

1. **Découpe sémantique sur les titres** (`MarkdownHeaderTextSplitter`) — chaque chunk porte
   automatiquement la section d'origine en métadonnée, ce qui rend les sources interprétables
   dans l'UI (badge « programme-lalla-home.md »).
2. **Sous-découpe en tokens** (`tiktoken`) — borne dure à 400 tokens, recouvrement 40 tokens.
   Choix justifié : 400 ≈ 1 500 caractères, soit la longueur typique d'une réponse
   contextualisée sans diluer le signal sémantique. Le recouvrement de 10 % évite de
   couper une phrase clé en deux.

**Spécificité e5** : la classe interne `_E5Embeddings` (`rag/ingest.py:113`) **préfixe
chaque texte** avec `passage: ` (documents) ou `query: ` (requêtes). Sans ces préfixes, le
recall cross-lingue chute fortement, en particulier pour la **darija** dont la couverture
e5 dépend explicitement de cette convention. Les vecteurs sont normalisés
(`encode_kwargs={"normalize_embeddings": True}`) pour fonctionner de pair avec l'espace
cosinus de ChromaDB.

**Métadonnées préservées** :

| Clé | Source | Utilisation |
|---|---|---|
| `source` | nom de fichier | badge UI + filtrage |
| `title` | frontmatter | en-tête de chunk dans le prompt |
| `category` | frontmatter | facettes futures |
| `tags` | frontmatter (aplati en chaîne) | recherche par mots-clés |
| `section` | header `##` | localisation fine |

### 3.3 Pipeline de recherche (`rag/retriever.py`)

```python
@lru_cache(maxsize=1)
def get_vector_store() -> Chroma:
    ...
    return Chroma(
        collection_name=config.COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(config.CHROMA_DIR),
    )

def retrieve_with_scores(query: str, k: int = config.TOP_K):
    store = get_vector_store()
    return store.similarity_search_with_relevance_scores(query, k=k)
```

- **`@lru_cache(maxsize=1)`** : le modèle d'embeddings (≈ 280 Mo) et l'index Chroma sont chargés
  **une seule fois** par process — la première requête paie le coût, les suivantes sont en RAM.
- **`TOP_K = 5`** : équilibre empirique. Trop bas → on rate les chunks de FAQ ou de procédure
  générale ; trop haut → le contexte se dilue et le LLM se perd. Cinq chunks de ~400 tokens
  donnent ~2 000 tokens de contexte, bien en-dessous des 8 192 de Llama 3.3.
- **Espace cosinus** : `similarity_search_with_relevance_scores` renvoie des scores normalisés
  dans `[0, 1]` (1 = très pertinent), affichés dans `sources_detailed` et exploitables côté UI.

### 3.4 Génération de réponse (`rag/chain.py`)

**Prompt système** (extrait, voir `rag/chain.py:22-37`) :

```
Tu es l'assistant virtuel de Station A, un incubateur entrepreneurial marocain.
Réponds UNIQUEMENT à partir du CONTEXTE fourni ci-dessous.

Règles :
- Réponds TOUJOURS dans la même langue / le même dialecte que la question :
  français → français, arabe standard → arabe, darija marocaine → darija.
- Sois clair, chaleureux et concis.
- Utilise exclusivement les informations présentes dans le contexte.
- N'invente jamais d'information (numéro, date, montant, URL).
- Si la réponse ne se trouve pas dans le contexte, réponds EXACTEMENT ceci :
  "{fallback}"

CONTEXTE :
{context}
```

**Détection de langue** (`api/main.py:81`) :

```python
def detect_language(text: str) -> str:
    if _ARABIC_RE.search(text):
        if any(marker in text for marker in _DARIJA_AR_MARKERS):
            return "darija"
        return "ar"
    words = set(re.findall(r"[a-z0-9]+", text.lower()))
    if words & _DARIJA_LATIN_MARKERS:
        return "darija"
    return "fr"
```

Heuristique délibérément simple :
- graphie arabe + marqueur darija (واش, بغيت, دابا…) → `darija` ;
- graphie arabe sans marqueur → `ar` ;
- arabizi (`bghit`, `wach`, `bzaf`, `3afak`…) → `darija` ;
- sinon → `fr`.

Cette détection **ne sert qu'à localiser le message de repli** (FALLBACK_ANSWERS dans
`rag/config.py:52`) — le LLM, lui, suit la consigne « réponds dans la même langue que la
question » et s'aligne tout seul.

**Chaîne LangChain** :

```python
chain = PROMPT | get_llm() | StrOutputParser()
response = chain.invoke({"context": context, "question": question, "fallback": fallback})
```

Si **aucun chunk** n'est récupéré (corpus vide ou requête hors sujet) — repli direct sans
appel LLM (économie de tokens + de latence).

### 3.5 Justification des choix de modèles

| Critère | e5-base (DEV) | voyage-3 (PROD) | OpenAI ada-002 |
|---|---|---|---|
| Multilingue FR/AR/darija | ✅ excellent (recall cross-lingue) | ✅ excellent | ⚠️ correct, pas pensé pour darija |
| Coût | 0 € (local) | ~0,02 $/M tokens | ~0,10 $/M tokens |
| Latence | locale (~50 ms / batch) | ~150 ms réseau | ~200 ms réseau |
| Souveraineté | totale | externalisée | externalisée |

**ChromaDB vs Pinecone / Qdrant**

| | ChromaDB | Pinecone | Qdrant |
|---|---|---|---|
| Mode embarqué | ✅ | ❌ (cloud only) | ✅ |
| Coût | 0 € | freemium, payant en prod | 0 € self-host |
| Adapté à 137 chunks | ✅ | sur-dimensionné | sur-dimensionné |
| Persistance fichier | ✅ (dossier `data/chroma_db/`) | géré côté cloud | ✅ |

Pour 137 chunks, ChromaDB suffit largement, ne nécessite aucun service externe et se
déploie partout (Vercel, Railway, machine locale).

**Groq Llama 3.3 70B vs Claude vs GPT-4o**

| | Groq Llama 3.3 70B (DEV) | Claude Sonnet 4.6 (PROD) | GPT-4o |
|---|---|---|---|
| Qualité FR/AR | bonne, suffisante pour un RAG | excellente, alignement RGPD-friendly | excellente |
| Latence first-token | **< 200 ms** (LPU Groq) | ~600 ms | ~500 ms |
| JSON mode | ✅ (`response_format`) | ✅ + `output_config` JSON schema | ✅ |
| Prompt caching | ❌ | ✅ (cache_control ephemeral) | ✅ |
| Coût démo | **gratuit** | ~3 $/M tokens entrée | ~5 $/M tokens entrée |

Groq pour la phase démo (vélocité + budget zéro), Claude pour la prod (qualité + caching).

---

## 4. La détection de profil

### 4.1 Algorithme d'extraction

Après **5 messages utilisateur** (`PROFILE_TRIGGER_COUNT` dans `ChatPage.jsx`), le front
déclenche automatiquement `POST /profile` avec les 5 derniers tours conservés. Le backend
(`api/main.py:445`) envoie à Groq :

```python
llm = get_llm().bind(response_format={"type": "json_object"})
response = llm.invoke([
    SystemMessage(content=PROFILE_SYSTEM_PROMPT),
    HumanMessage(content=f"Conversation :\n{convo}"),
])
```

Le `response_format` mode JSON garantit que la sortie est *toujours* un objet JSON valide
(plus de parsing fragile à base de regex). Un **parseur de filet** (`_parse_json_object`) gère
quand même les barrières Markdown (```` ```json ... ``` ````) au cas où.

### 4.2 Onze règles de recommandation prioritaires

Le prompt système expose explicitement la hiérarchie de décision :

```
PRIORITÉ ABSOLUE des règles (dans cet ordre) :
1. genre=femme ET besoin=formation ET secteur artisanat/métier  → Lalla_Home
2. genre=femme ET besoin=autonomie économique                   → Lalla_Home
3. secteur=artisanat ET besoin=digitalisation                   → CraftPreneur
4. besoin=emploi/insertion                                      → BoostJob
5. secteur=robotique/tech                                       → Robotika
6. besoin=e-commerce                                            → Digipreneur
7. ville=Khémisset ET age 18-40                                 → INDH_Khemisset
8. besoin=financement INDH                                      → Fundpreneur_INDH
9. novice + idée non concrétisée                                → Fikra
10. projet structuré + financement                              → Tamwil
11. entreprise existante                                        → Wajed
```

Une note de désambiguïsation est ajoutée pour éviter une erreur fréquente :
> *« Une femme débutante cherchant une formation métier → Lalla_Home, PAS Fikra. »*

### 4.3 Schéma JSON structuré

```json
{
  "profil": "novice" | "structure" | "operationnel" | null,
  "secteur": "agriculture" | "textile" | "tech" | "artisanat" | "commerce" | "autre" | null,
  "besoin": "financement" | "formation" | "accompagnement" | "marché" | null,
  "ville": "<string ou null>",
  "programme_recommande": "Lalla_Home" | "CraftPreneur" | "BoostJob" | "Robotika"
                       | "Digipreneur" | "INDH" | "INDH_Khemisset"
                       | "Fundpreneur_INDH" | "Fikra" | "Tamwil"
                       | "Wajed" | "CFYE" | null,
  "raison": "<explication courte en français>",
  "confiance": <float dans [0, 1]>
}
```

### 4.4 Validation Pydantic v2 (`api/main.py:191`)

```python
class ProfileResponse(BaseModel):
    session_id: str
    profil: Optional[Literal["novice", "structure", "operationnel"]] = None
    secteur: Optional[Literal["agriculture","textile","tech","artisanat","commerce","autre"]] = None
    besoin: Optional[Literal["financement","formation","accompagnement","marché"]] = None
    ville: Optional[str] = None
    programme_recommande: Optional[Literal[
        "Lalla_Home","CraftPreneur","BoostJob","Robotika","Digipreneur",
        "INDH","INDH_Khemisset","Fundpreneur_INDH","Fikra","Tamwil","Wajed","CFYE",
    ]] = None
    raison: str = ""
    confiance: float = Field(0.0, ge=0.0, le=1.0)
```

Tout token hors énumération déclenche un **ValidationError → HTTP 422**. C'est **le filet
de sécurité** qui transforme une sortie LLM stochastique en API contractuelle.

### 4.5 Normalisation des tokens

Le LLM écrit parfois « Lalla Home » (espace), « lalla_home » (minuscules) ou « INDH Khémisset »
au lieu du token strict. La fonction `_normalize_programme` (`api/main.py:329`) absorbe ces
variations :

```python
_PROGRAMME_ALIASES = {
    "lalla home": "Lalla_Home",
    "boost job": "BoostJob",
    "indh khemisset": "INDH_Khemisset",
    "indh mohammedia": "INDH",
    "fundpreneur indh": "Fundpreneur_INDH",
    ...
}

def _normalize_programme(value: object) -> Optional[str]:
    if not isinstance(value, str): return None
    raw = value.strip()
    if raw in _PROGRAMMES: return raw
    key = re.sub(r"\s+", " ", raw.lower().replace("-", " ").replace("_", " ")).strip()
    return _PROGRAMME_ALIASES.get(key)
```

### 4.6 Confiance minimale 0.5

```python
if confiance < 0.5:
    programme = None
```

Contrat fort : **sous 0.5 de confiance, aucun programme n'est recommandé**. Le frontend
affiche alors *« Continuez la conversation pour affiner votre profil »* — au lieu de pousser
le porteur dans un mauvais dispositif.

### 4.7 Cas d'usage testés

| Conversation utilisateur (5 messages) | Profil détecté | Programme | Conf. |
|---|---|---|---|
| Femme, Rabat, couture, veut un atelier et un statut | novice / artisanat / formation | **Lalla_Home** | 0.92 |
| Étudiant Khémisset, idée de startup, 22 ans | novice / tech / accompagnement | **INDH_Khemisset** | 0.85 |
| Coopérative de tapis, veut vendre en ligne | structure / artisanat / marché | **CraftPreneur** | 0.88 |
| « bghit nakhdem » (darija) | — | null | 0.30 |
| TPE existante de logistique, cherche levée | operationnel / autre / financement | **Wajed** | 0.78 |

---

## 5. L'intégration Odoo

### 5.1 Architecture Docker

```yaml
# docker-compose.yml
services:
  db:    # postgres:15
    environment: { POSTGRES_DB: postgres, POSTGRES_USER: odoo, POSTGRES_PASSWORD: odoo }
    volumes: [ odoo-db:/var/lib/postgresql/data ]

  odoo:  # odoo:17
    depends_on: [ db ]
    ports: [ "8069:8069" ]
    volumes: [ odoo-data:/var/lib/odoo ]
```

Stack autonome : `docker compose up -d` → Odoo accessible sur `http://localhost:8069`,
base `stationa` (admin/admin), modules CRM + Account + Analytic installés.

### 5.2 Client JSON-RPC custom (`backend/odoo/client.py`)

**Pourquoi écrire un client maison** plutôt que d'utiliser `odoorpc` ou `xmlrpc.client` ?

1. **Import-safe** : aucune dépendance externe (stdlib uniquement, `urllib`) → l'import ne
   lève jamais d'erreur, même si Odoo est down ; les erreurs ne surgissent qu'au premier
   appel et sont remontées comme `OdooError`. **C'est la condition technique de la dégradation
   gracieuse** : `/lead` ne dépend pas du démarrage d'Odoo.
2. **Aucune dépendance pip supplémentaire** : `urllib` suffit, on évite un point de friction
   dans la chaîne de build.
3. **JSON-RPC > XML-RPC** : performance + lisibilité du protocole + payload UTF-8 propre.

```python
class OdooClient:
    def _jsonrpc(self, service, method, args):
        payload = {"jsonrpc":"2.0","method":"call","id":1,
                   "params":{"service":service,"method":method,"args":args}}
        request = urllib.request.Request(f"{self.url}/jsonrpc",
                                         data=json.dumps(payload).encode(),
                                         headers={"Content-Type":"application/json"})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as resp:
                body = json.loads(resp.read().decode())
        except urllib.error.URLError as exc:
            raise OdooError(f"Connexion Odoo impossible ({self.url}) : {exc}") from exc
        ...
```

### 5.3 `sync_lead` : les 5 étapes (`backend/odoo/crm.py:74`)

```
┌─────────────────────────────────────────────────────────────┐
│ Étape │ Modèle Odoo            │ Action                      │
├───────┼────────────────────────┼─────────────────────────────┤
│ 1     │ res.partner            │ search par phone, sinon create
│ 2     │ utm.source             │ find_or_create("ESTIA Chatbot")
│ 3     │ crm.tag                │ tag programme + tag pôle
│ 4     │ crm.stage              │ "Qualifié par ESTIA"
│ 5     │ crm.lead               │ create avec partner + source + tags + stage
└───────┴────────────────────────┴─────────────────────────────┘
```

**Code annoté** :

```python
def sync_lead(lead, programme=None):
    client = get_client()
    client.authenticate()             # lève OdooError si down -> intercepté par /lead

    # 1) Contact
    if phone:
        found = client.call("res.partner", "search", [[["phone","=",phone]]], {"limit":1})
        partner_id = found[0] if found else None
    if partner_id is None:
        partner_id = client.call("res.partner", "create",
                                 [{"name":name, "phone":phone, "city":city}])

    # 2) Source UTM
    source_id = _find_or_create(client, "utm.source",
                                [["name","=",SOURCE_NAME]], {"name":SOURCE_NAME})

    # 3) Tags (programme + pôle)
    tag_ids = []
    for tag_name in [programme, pole]:
        if tag_name:
            tag_ids.append(_find_or_create(client, "crm.tag", ...))

    # 4) Étape "Qualifié par ESTIA"
    stage_ids = client.call("crm.stage", "search",
                            [[["name","=","Qualifié par ESTIA"]]])

    # 5) Création du lead
    lead_id = client.call("crm.lead", "create", [{
        "name": f"Lead ESTIA — {label} — {name}",
        "partner_id": partner_id,
        "source_id": source_id,
        "tag_ids": [(6, 0, tag_ids)],
        "stage_id": stage_ids[0] if stage_ids else False,
        ...
    }])
```

### 5.4 Mapping pôles analytiques

`backend/odoo/crm.py:27` est la **source unique de vérité** réutilisée par `/lead`, le
dashboard et les scripts de setup :

| Pôle | Programmes | Compte analytique |
|---|---|---|
| **B2G** (7) | Fikra, CFYE, INDH, Fundpreneur_INDH, Lalla_Home, Robotika *(+ Wajed côté incub.)* | B2G — Programmes publics |
| **B2B/B2C** (4) | Tamwil, Wajed, BoostJob, Digipreneur | B2B/B2C — Formations et services |
| **Twiza** (1) | CraftPreneur | Twiza — Marketplace et commissions |

> Note : la table `POLE_BY_PROGRAMME` du code mappe **Wajed → B2B/B2C** et **Robotika → B2G**
> (à confirmer côté métier).

`crm.lead` ne possède **pas de champ analytique standard** en Odoo 17 : le pôle est porté
par un **tag** (`crm.tag`) + tracé dans la description. Un `try/except` tente quand même
`write({"analytic_account_id": …})` au cas où un module l'expose. Ce design supporte un futur
basculement vers un module analytique dédié sans refactorer le client.

### 5.5 Dégradation gracieuse

Toute la chaîne Odoo respecte une règle d'or : **l'absence d'Odoo n'empêche pas le lead** :

```python
# api/main.py:411 (endpoint /lead)
try:
    from backend.odoo.crm import sync_lead
    result = sync_lead(lead.model_dump(), programme=programme)
    odoo_lead_id = result.get("lead_id")
    odoo_status = "synced"
except Exception as exc:                          # OdooError ou tout imprévu
    logger.warning("Odoo indisponible, lead conservé localement : %s", exc)
    # odoo_status reste "odoo_unavailable", lead.id existe quand même
return LeadResponse(id=lead_id, status="received",
                    odoo_lead_id=odoo_lead_id, odoo_status=odoo_status)
```

Côté front, l'utilisateur voit `/confirmation` quoi qu'il arrive — la friction technique
est invisible pour le porteur.

### 5.6 Setup automatique (`scripts/setup_odoo.py`)

Script **idempotent** : recherche-avant-création (`ensure(...)`), `try/except` par bloc,
exit-code clair. Crée :
- le plan analytique « Station A »,
- les **3 comptes analytiques** par pôle,
- les **5 étapes CRM** (Nouveau lead → … → Converti),
- la **source UTM** « ESTIA Chatbot ».

Sortie réelle (extrait, après premier run) :

```
→ Connexion à Odoo : http://localhost:8069 (db=stationa, user=admin)
✓ Connexion Odoo OK
[1/3] Plan & comptes analytiques
  ✗ Analytique ignoré : Access Denied… (groupe Technical/Show Full Accounting Features manquant)
[2/3] Étapes CRM
  ✓ Étape « Nouveau lead » : créé (id=1)
  ✓ Étape « Qualifié par ESTIA » : créé (id=2)
  …
[3/3] Source UTM
  ✓ Source « ESTIA Chatbot » : créée (id=1)
```

---

## 6. Le Dashboard intelligent

### 6.1 Trois onglets, une seule page

| Onglet | Endpoint | Rôle |
|---|---|---|
| 📊 **Analyse** | `GET /dashboard/stats` | KPIs + camembert pôles + barres programmes + trend mensuel |
| 🔮 **Prédictions** | `GET /dashboard/predictions` | Prévision hebdo, programme en hausse, alertes |
| 📣 **Marketing IA** | `POST /dashboard/marketing/message` | Génération WhatsApp / Email / SMS |

### 6.2 API endpoints

**`GET /dashboard/stats`** (`api/routes/odoo_dashboard.py:62`) — agrège par pôle + programme
+ mois en multipliant les `search_count` filtrés par `tag_ids.name`. Filtre commun
`[["source_id.name", "=", "ESTIA Chatbot"]]` pour ne compter QUE les leads issus du chatbot.

**`GET /dashboard/leads`** — paramètres `limite` (1-200), `pole`, `programme`. Résout les
`tag_ids` en noms (un seul appel `crm.tag.read`) pour reconstruire programme + pôle de chaque
lead. Renvoie nom / programme / pôle / date / statut.

**`GET /dashboard/predictions`** — voir 6.3.

**`POST /dashboard/marketing/message`** — body `{segment, programme, canal}` → renvoie
`{message, objet, cta, source: "claude" | "demo"}`.

### 6.3 Algorithme de prédiction

```python
# Comptes hebdomadaires sur les 8 dernières semaines
for i in range(7, -1, -1):
    start = now - timedelta(days=7 * (i + 1))
    end   = now - timedelta(days=7 * i)
    semaines.append({"semaine": f"S-{i}", "count": _count_between(client, start, end)})

# Prévision = moyenne des 4 dernières semaines
four = counts[-4:] or [0]
prevision = round(sum(four) / len(four))

# Programme en hausse = max(recent 7j - precedent 7j) sur les programmes ayant ≥ 1 lead
for prog in PROGRAMMES:
    recent    = _count_between(client, now - 7j, now,        [tag=prog])
    precedent = _count_between(client, now - 14j, now - 7j,  [tag=prog])
    croissance = recent - precedent

# Taux conversion réel = leads à "Converti" / total
taux = convertis / total
```

**Système d'alertes à trois niveaux** :

| Niveau | Couleur | Condition |
|---|---|---|
| 🔴 Rouge | Critique | `taux_conversion < 20 %` |
| 🟠 Orange | Vigilance | `counts[-1] < counts[-2] < counts[-3]` (baisse 2 semaines) |
| 🟢 Vert | Sain | aucune des deux conditions ci-dessus |

**Trade-off conscient** : moyenne mobile 4-semaines plutôt qu'ARIMA. À ce volume (< 200
leads/mois) un ARIMA serait sur-paramétré. Une moyenne pondérée + détection de saisonnalité
est à ajouter quand le corpus atteindra 12 mois.

### 6.4 Génération marketing IA (`marketing_message`)

**Prompt système** structuré + mis en cache :

```python
_MARKETING_SYSTEM = (
  "Tu es ESTIA, l'assistante IA marketing de Station A Corporation… "
  "- WhatsApp : très court, 1-2 emojis maximum.\n"
  "- SMS : ultra court (≤ 160 caractères), sans emoji.\n"
  "- Email : objet accrocheur + corps de 2-3 phrases.\n"
  'Réponds UNIQUEMENT en JSON valide avec les clés : "message", "objet", "cta".'
)

response = client.messages.create(
    model="claude-sonnet-4-6",
    system=[{"type":"text", "text":_MARKETING_SYSTEM,
             "cache_control":{"type":"ephemeral"}}],   # ← prompt caching
    output_config={"format": {"type":"json_schema", "schema":_MARKETING_SCHEMA}},
    messages=[{"role":"user","content":user_prompt}],
)
```

**Output JSON schema** Anthropic — la réponse est **structurellement garantie** côté API,
plus de regex.

**Mode démo** : si `ANTHROPIC_API_KEY` est absent OU si le SDK n'est pas installé OU si
l'appel échoue → fallback templated avec `source: "demo"`. L'UI affiche un badge *Mode démo*.

---

## 7. Le Frontend React

### 7.1 Architecture des composants

```
src/
├── App.jsx                  ─ Router + AppProvider
├── context/
│   └── AppContext.jsx       ─ useApp() : profil partagé entre /chat et /candidature
├── hooks/
│   ├── useChat.js           ─ état conversation + appel POST /chat
│   └── useProfile.js        ─ déclenche POST /profile
├── utils/
│   └── api.js               ─ fetch wrappers + createSessionId + isRtl
├── pages/
│   ├── LandingPage.jsx      ─ hero, cartes, valeurs, mini-démo
│   ├── ChatPage.jsx         ─ messages + indicator + carte profil
│   ├── CandidaturePage.jsx  ─ formulaire prérempli
│   ├── ConfirmationPage.jsx ─ accusé + statut Odoo
│   └── DashboardPage.jsx    ─ 3 onglets recharts
└── components/
    ├── AvatarSTIA.jsx       ─ réseau de neurones néon orange (réutilisable)
    ├── AvatarESTIA.jsx
    ├── MessageBubble.jsx    ─ bulle user (orange) / bot (blanche)
    ├── TypingIndicator.jsx
    ├── ProfileCard.jsx      ─ carte profil + jauge de confiance
    ├── DashboardPreview.jsx
    ├── SourceBadge.jsx      ─ pastille de source RAG
    └── SuggestionChips.jsx
```

### 7.2 Routage (5 pages)

```jsx
<BrowserRouter>
  <Routes>
    <Route path="/"             element={<LandingPage />} />
    <Route path="/chat"         element={<ChatPage />} />
    <Route path="/candidature"  element={<CandidaturePage />} />
    <Route path="/confirmation" element={<ConfirmationPage />} />
    <Route path="/dashboard"    element={<DashboardPage />} />
    <Route path="*"             element={<Navigate to="/" replace />} />
  </Routes>
</BrowserRouter>
```

### 7.3 State management

Choix volontaire de **`useContext` minimaliste** (pas de Redux / Zustand) pour partager
**uniquement** le profil détecté entre `/chat` (où il naît) et `/candidature` (où il
pré-remplit le formulaire). Tout le reste est local au hook.

```jsx
// AppContext.jsx
export function AppProvider({ children }) {
  const [profile, setProfile] = useState(null);
  return <AppContext.Provider value={{ profile, setProfile }}>{children}</AppContext.Provider>;
}
```

### 7.4 Hook `useChat`

État : `messages` (tableau), `sessionId` (`useRef`, stable sur la vie du composant), `loading`.
Méthodes : `sendMessage(text)`, `addProfileCard(profile)`.

Le hook gère :
- l'ajout immédiat du message utilisateur (UI optimiste) ;
- l'appel `/chat` ;
- la détection RTL (arabe / darija) pour activer `dir="rtl"` sur la bulle ;
- un message d'erreur convivial en cas de timeout serveur ;
- la sérialisation cohérente du `session_id` retourné par le backend.

### 7.5 Déclenchement automatique du profil

```jsx
// ChatPage.jsx
const PROFILE_TRIGGER_COUNT = 5;
const userCount = messages.filter((m) => m.role === "user").length;

useEffect(() => {
  if (userCount >= PROFILE_TRIGGER_COUNT && !analyzeTriggeredRef.current && !loading) {
    analyzeTriggeredRef.current = true;     // garde-fou : une seule analyse
    analyzeProfile(messages, sessionId);
  }
}, [userCount, loading, messages, sessionId, analyzeProfile]);
```

Garde-fou via `useRef` : aucun re-déclenchement, même si React re-render.

### 7.6 Composants clés

**`AvatarSTIA`** — SVG réseau de neurones (orange néon `#E8611A`) avec filtre `feGaussianBlur`
pour l'effet halo. Props `size` + `bgColor` (`transparent` laisse apparaître l'arrière-plan).
`overflow: hidden` + `border-radius: 50%` clippent le SVG carré en disque parfait.

**`MessageBubble`** — bulle user à droite (`bg-[#E8611A]`, `text-white`), bulle bot à gauche
(`bg-white` + bordure subtile + ombre). Distinction visuelle erreur (rouge).

**`ProfileCard`** — bordure `border-2 border-accent`, jauge de confiance proportionnelle,
gestion explicite du cas `lowConfidence` (< 0.5).

**`DashboardPreview`** — composant Landing qui montre un mini-graphe statique pour
illustrer le dashboard sans charger recharts plein écran.

### 7.7 Design system

Palette **tri-couleur** définie dans `index.css` (CSS variables → classes Tailwind
auto-générées) :

| Token | Hex | Usage |
|---|---|---|
| `--color-accent` | `#E8611A` | Orange Station A, CTA, bulles user |
| `--color-teal` | `#00A896` | Programmes |
| `--color-blue` | `#4A90D9` | Formations |
| `--color-navy` | `#0D1B2A` | Footer, sidebar dashboard |
| `--color-accent-soft` | `#FFE8DA` | Backgrounds doux, hover |
| `--color-success` | `#00C896` | Confirmations |

**Polices** : `Syne` (titres) + `Inter` (corps), exposées comme `font-syne` / `font-inter`.

**Responsive** : Tailwind v4 `@theme` + classes utilitaires. Le dashboard reste lisible
sur tablette (1024 px) ; le chat est mobile-first.

---

## 8. Sécurité et robustesse

### 8.1 Validation Pydantic stricte

Tous les endpoints contractualisent leurs schémas via Pydantic v2 :
- `ChatRequest` : champ `message` requis (alias `question`) ;
- `ProfileResponse` : `Literal[...]` sur 3 champs critiques + `Field(ge=0.0, le=1.0)` sur la
  confiance ;
- `Lead` : champs minimaux `name`, `telephone` obligatoires.

Une réponse LLM hors-enum est **rejetée par le serveur** (HTTP 422) avant d'atteindre le
client.

### 8.2 Dégradation gracieuse Odoo

Trois niveaux de filets :

1. **Import paresseux** : `from backend.odoo.crm import sync_lead` est dans le `try` du
   handler `/lead` — l'API démarre même si le module a un souci d'import.
2. **Exception large** : `except Exception` (et non `OdooError`) → tout imprévu est avalé,
   loggé en `warning`, le lead reste reçu côté front.
3. **Status explicite** dans la réponse : `odoo_status: "synced" | "odoo_unavailable"` —
   l'UI peut donc adapter son message à l'opérateur si besoin.

### 8.3 CORS

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        # DEV : ouvert
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

À durcir en production : remplacer `*` par les domaines réels (`https://estia.stationa.co`,
…). Documenté comme TODO de prod.

### 8.4 Variables d'environnement (`.env`)

Aucune clé n'est jamais codée en dur. `.env.example` documente les variables sans valeur :
- `GROQ_API_KEY` (DEV LLM) ;
- `ANTHROPIC_API_KEY` (PROD LLM + marketing dashboard) ;
- `VOYAGE_API_KEY` (PROD embeddings) ;
- `ODOO_URL` / `ODOO_DB` / `ODOO_USERNAME` / `ODOO_PASSWORD`.

`config.require_keys()` lève une `EnvironmentError` claire si une clé manque au démarrage du
sous-système concerné.

### 8.5 Gestion d'erreurs

| Type d'erreur | Statut HTTP | Traduction côté UI |
|---|---|---|
| Question vide | 422 | « Veuillez écrire un message. » |
| Vector store absente | 503 | (jamais en prod, vérifié au build) |
| Clé LLM manquante | 500 | « Configuration manquante. » |
| JSON LLM invalide (/profile) | 422 | « Réessayez plus tard. » |
| Odoo down | (silencieux) | Lead conservé, `odoo_status=odoo_unavailable` |

### 8.6 Logs structurés

`logging.basicConfig(level=logging.INFO)` + logger nommés (`stationa.api`, `stationa.odoo`).
Chaque opération critique trace son contexte :

```
INFO  stationa.api  [lead] {'name':'Fatima','telephone':'0612...'} id=<uuid>
INFO  stationa.api  [lead->odoo] crm.lead id=42 pôle=B2G programme=Lalla_Home
WARN  stationa.api  [lead->odoo] Odoo indisponible, lead conservé localement : ...
INFO  stationa.odoo Connexion Odoo OK (db=stationa, uid=2).
```

### 8.7 Tests end-to-end validés (snapshot 2026-06-04)

| Test | Statut |
|---|---|
| `POST /chat` FR/AR/darija | ✅ Réponse + sources |
| `POST /profile` (5 messages) | ✅ JSON valide + programme normalisé |
| `POST /lead` avec Odoo up | ✅ `{"odoo_lead_id":1,"odoo_status":"synced"}` |
| `POST /lead` avec Odoo down | ✅ Lead reçu, `odoo_status=odoo_unavailable` |
| `GET /dashboard/stats` | ✅ Compteurs réels |
| `POST /dashboard/marketing/message` sans clé | ✅ Repli démo |
| `npm run build` frontend | ✅ vert (~680 Ko bundle) |

---

## 9. Métriques de performance

| Indicateur | Valeur mesurée (DEV, machine locale) | Source |
|---|---|---|
| Temps de réponse `/chat` (cold-start) | ~3,5 s | premier appel (chargement Chroma + e5) |
| Temps de réponse `/chat` (warm) | **~2,0–2,5 s** | LangChain + Groq Llama 70B |
| Temps `/profile` | ~3,0–4,0 s | Groq JSON mode sur 5 messages |
| Temps `sync_lead` Odoo | ~400–600 ms | 6 appels JSON-RPC séquentiels |
| Taille knowledge base | **137 chunks** sur **28 fichiers MD** | `python -m rag.ingest --force` |
| Couverture programmes | **12/12** documentés | `data/knowledge-base/programmes/` |
| Bundle frontend (gzip) | ~210 Ko | `vite build` |
| Bundle frontend (raw) | ~680 Ko | id. |
| Latence first-token Groq | < 200 ms | LPU Groq |
| Mémoire embeddings e5-base | ~280 Mo | chargée 1x via `@lru_cache` |

**Budget tokens par requête** (`/chat`) :
- contexte (5 chunks × ~400 tok) ≈ 2 000 tok ;
- prompt système + question ≈ 300 tok ;
- réponse cap à 1 024 tok (`LLM_MAX_TOKENS`).

---

## 10. Comparaison avant / après

| Indicateur | Avant ESTIA | Avec ESTIA |
|---|---|---|
| Canal de premier contact | Téléphone unique `0630360322` | Chat 24/7 multilingue + téléphone |
| Disponibilité réponse FAQ | heures de bureau (~8h/j) | **24h/24, 7j/7** |
| Langues supportées | FR + arabe oral | **FR + AR + Darija** (graphies arabe & arabizi) |
| Temps moyen de réponse aux 10 questions les plus fréquentes | ~24 h (rappel humain) | **~2,5 s** (réponse RAG sourcée) |
| Orientation programme | manuel, basé sur l'expertise du chargé | **automatique** après 5 échanges (11 règles priorisées) |
| Lead → CRM | saisie manuelle dans tableur | **synchronisation automatique** vers Odoo CRM 17 |
| Segmentation analytique | absente | **3 pôles** (B2G / B2B-B2C / Twiza) + tags programme |
| Pilotage | reporting manuel mensuel | **dashboard temps-réel** (stats / prédictions / marketing IA) |
| Génération de campagnes | équipe communication, ~1 j de cycle | **30 s** via `POST /dashboard/marketing/message` |
| Coût marginal d'une réponse | temps humain | **gratuit (DEV)** ou ~0,001 $ (Claude PROD) |
| Risque d'erreur (montant, date) | dépend du chargé | **zéro hors-base** (RAG strict + fallback) |
| Traçabilité conversation | absente | `session_id` + sources citées dans chaque réponse |

---

## 11. Perspectives d'évolution

### 11.1 Phase production (court terme, ~10 $)

| Bascule | Action | Coût attendu |
|---|---|---|
| LLM | `ChatGroq` → `ChatAnthropic(model="claude-sonnet-4-6")` | ~3 $/M tok entrée + caching |
| Embeddings | `_E5Embeddings` → `VoyageAIEmbeddings(model="voyage-3")` | ~0,02 $/M tok |
| Vector DB | Conservée (137 chunks suffisent à Chroma) | 0 € |
| Hébergement front | **Vercel** (Vite/React) | tier gratuit suffisant |
| Hébergement back | **Railway** ou **Render** (FastAPI + Chroma persistant) | ~5 $/mois |
| Hébergement Odoo | VPS OVH 2 vCPU / 4 Go | ~5 $/mois |
| Domaines | `estia.stationa.co` | 0 € (sous-domaine existant) |
| CORS | Restreindre aux origines de prod | 0 € |

### 11.2 Améliorations fonctionnelles

1. **WhatsApp Business API** : recevoir / envoyer dans le canal préféré des marocains.
2. **Notifications email automatiques** : transition d'étape CRM (`Qualifié → Inscrit`) →
   email transactionnel via Odoo Mail.
3. **Module formations dans Odoo** : suivi cohorte, taux d'achèvement, certifications.
4. **Analyse de sentiment** des conversations (CamemBERT / XLM-R) pour détecter les
   porteurs frustrés et router en priorité vers un humain.
5. **Recommandations cross-programme** : un porteur Fikra peut bénéficier de Robotika en
   complément — détection par règles puis renforcement par embeddings de profils.
6. **Mémoire long-terme par `session_id`** : aujourd'hui chaque conversation est sans
   mémoire entre sessions ; un store léger (Redis + table `conversations`) permettrait
   un suivi multi-visites.
7. **A/B testing prompts marketing** : générer 3 variantes par campagne, mesurer le
   taux de clic.

### 11.3 Améliorations techniques

- **Hybrid retrieval** (BM25 + dense) pour les questions à entités précises (« combien de
  projets accompagnés en INDH Mohammedia ? »).
- **Re-ranking** par un cross-encoder léger (`bge-reranker`) sur les top-20 → top-5.
- **Streaming SSE** des réponses (`StreamingResponse` FastAPI + `EventSource` côté front).
- **Observabilité** : LangSmith ou Langfuse pour tracer les pipelines RAG en prod.

---

## 12. Difficultés techniques rencontrées

| # | Problème | Diagnostic | Résolution |
|---|---|---|---|
| 1 | `langchain-voyageai` incompatible Python 3.14 | Pas encore de wheel | Garder Python 3.11/3.12 pour PROD ; rester sur e5-base local en DEV |
| 2 | Docker Desktop instable sur Windows (WSL2) | Backend WSL2 + reboot Hyper-V | Utiliser `wsl --shutdown` + redémarrer Docker Desktop avant `docker compose up -d` |
| 3 | IDs SVG dupliqués (`#neon`, `#hub`) entre `AvatarSTIA` et `AvatarESTIA` | Plusieurs instances dans le DOM → conflit de défs SVG | Renommer en `#neon-estia` / `#hub-estia` / `#aura-estia` (suffix par composant) |
| 4 | « Socket zombie » uvicorn (port 8000 occupé après Ctrl+C) | Reload + watcher mal terminé sur Windows | Forcer `taskkill /F /IM python.exe` ou lancer sur `--port 8001` |
| 5 | Encodage `cp1252` Windows brise les caractères arabes dans les logs | Console PowerShell par défaut | Variable d'environnement `PYTHONUTF8=1` et `chcp 65001` |
| 6 | `POST /web/database/create` Odoo renvoie 200 mais ne crée pas la DB | Endpoint HTML, pas API | Création **via XML-RPC** `/xmlrpc/2/db.create_database` |
| 7 | `setup_odoo.py` bloque sur le plan analytique | `admin` n'a pas le groupe `Technical/Show Full Accounting Features` | `try/except` autour du bloc → on continue ; tag pôle + description portent l'info |
| 8 | Sortie LLM hors enum (« Lalla Home » au lieu de « Lalla_Home ») | Le modèle aligne sur l'humain | `_normalize_programme` + `_PROGRAMME_ALIASES` côté serveur, garde-fou Pydantic |
| 9 | Frontend `<select>` désaligné de l'enum API (4 vs 11 options) | Évolution du backend non répercutée | Mise à jour `CandidaturePage.PROGRAMMES` (memoire mémoire à jour 2026-06) |
| 10 | Profil détecté à la deuxième conversation (re-render React) | `useEffect` qui re-déclenche `analyzeProfile` | `useRef` `analyzeTriggeredRef` + `profileShownRef` (garde-fous) |
| 11 | Premier `POST /chat` lent (~5 s) | Chargement à froid de e5-base + index Chroma | `@lru_cache(maxsize=1)` sur `get_vector_store` et `get_llm` |
| 12 | Dashboard plein de zéros au démarrage | Comptes analytiques absents (item 7) | Bascule en `MOCK_STATS` + badge *Mode démo* tant que `odoo_disponible=false` |

---

## 13. Bibliographie technique

### Articles & papers

- **Lewis et al. (2020)** — *Retrieval-Augmented Generation for Knowledge-Intensive NLP
  Tasks*. NeurIPS. [https://arxiv.org/abs/2005.11401](https://arxiv.org/abs/2005.11401)
  → Pose les bases formelles du RAG : récupération + génération conditionnée.
- **Wang et al. (2024)** — *Multilingual E5 Text Embeddings: A Technical Report*. Microsoft.
  [https://arxiv.org/abs/2402.05672](https://arxiv.org/abs/2402.05672) → Justifie les
  préfixes `query:` / `passage:` et les performances cross-lingues exploitées en darija.
- **Karpukhin et al. (2020)** — *Dense Passage Retrieval for Open-Domain Question
  Answering*. EMNLP. → Cadre théorique du retrieval dense top-k.
- **Reimers & Gurevych (2019)** — *Sentence-BERT*. EMNLP. → Architecture des bi-encoders
  cosinus.

### Documentation officielle

- **LangChain 0.3** — [https://python.langchain.com/](https://python.langchain.com/)
  → Chaînes `Prompt | LLM | OutputParser`, splitters Markdown, intégration Chroma.
- **ChromaDB** — [https://docs.trychroma.com/](https://docs.trychroma.com/)
  → API persistance, espace cosinus, `similarity_search_with_relevance_scores`.
- **FastAPI** — [https://fastapi.tiangolo.com/](https://fastapi.tiangolo.com/)
  → ASGI, validation Pydantic, OpenAPI auto.
- **Pydantic v2** — [https://docs.pydantic.dev/latest/](https://docs.pydantic.dev/latest/)
  → `Literal`, `Field(ge, le)`, validation stricte.
- **Odoo 17 — External API** — [https://www.odoo.com/documentation/17.0/developer/reference/external_api.html](https://www.odoo.com/documentation/17.0/developer/reference/external_api.html)
  → JSON-RPC `/jsonrpc`, méthode `execute_kw`, modèles CRM.
- **Anthropic — Prompt caching** — [https://docs.anthropic.com/en/docs/build-with-claude/prompt-caching](https://docs.anthropic.com/en/docs/build-with-claude/prompt-caching)
  → `cache_control: {type: "ephemeral"}` exploité dans `/dashboard/marketing/message`.
- **Anthropic — Structured Outputs (JSON schema)** — [https://docs.anthropic.com/en/docs/build-with-claude/structured-outputs](https://docs.anthropic.com/en/docs/build-with-claude/structured-outputs)
  → `output_config.format.json_schema`.
- **Groq — JSON mode** — [https://console.groq.com/docs/text-chat#json-mode](https://console.groq.com/docs/text-chat#json-mode)
  → `response_format={"type":"json_object"}`.

### Patterns RAG (industriels)

- **Retrieval-Augmented Generation: A Survey** — Gao et al., 2024. → Taxonomie des
  variantes (naïf, avancé, modulaire) ; ESTIA implémente le RAG **avancé naïf** (mono-tour,
  top-k cosinus, prompt mono-stage), suffisant pour la taille du corpus.
- **Best practices RAG production** — Pinecone, Weaviate, Anthropic cookbooks. → Justifient
  TOP_K=5, recouvrement 10 %, normalisation cosinus.

### Frontend & design

- **React 19** — [https://react.dev/](https://react.dev/) → hooks, useRef garde-fous,
  `useEffect` déclenchement contrôlé.
- **Tailwind v4 + `@theme`** — [https://tailwindcss.com/docs/theme](https://tailwindcss.com/docs/theme)
  → tokens CSS deviennent des classes utilitaires.
- **Recharts 3** — [https://recharts.org/](https://recharts.org/) → composants
  déclaratifs Bar / Pie / Line / `ResponsiveContainer`.
- **Vite 8** — [https://vitejs.dev/](https://vitejs.dev/) → HMR, code splitting.

---

> *Document rédigé le 2026-06-06 — analyse fondée sur l'état réel du code dans
> `C:\Users\HP\Desktop\STATIONIA\` (137 chunks, 28 MD, 12 programmes, 11 tokens canoniques,
> 5 endpoints, 5 pages).* — **Sanaa Ammar**
