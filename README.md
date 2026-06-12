# ESTIA — Assistant IA de Station A Corporation

> Chatbot multilingue (FR / AR / Darija) qui qualifie les entrepreneurs et
> synchronise les leads dans Odoo CRM, avec dashboard analytique intégré.

**Projet PFE — Sanaa Ammar — Soutenance 15 juin 2026**

---

## 🎯 Vue d'ensemble

ESTIA répond aux questions des entrepreneurs sur les **12 programmes** de
Station A, détecte automatiquement leur profil après 5 échanges, recommande
le programme adapté et crée un lead dans **Odoo CRM**. Un dashboard fournit
analytics, prédictions hebdomadaires et génération marketing par IA. Une couche
de **notifications** (WhatsApp + Email, multi-providers) confirme les leads,
informe des changements d'étape CRM et diffuse les campagnes marketing.

## 🛠️ Stack technique

| Couche | Technologie |
|--------|-------------|
| Frontend | React 19 + Vite 8 + Tailwind v4 + Recharts |
| Backend | Python 3.11+ + FastAPI + Pydantic v2 |
| RAG | LangChain 0.3 + ChromaDB (cosine) |
| LLM | Groq LLaMA 3.3 70B (dev) / Anthropic Claude Sonnet 4.6 (prod) |
| Embeddings | intfloat/multilingual-e5-base (local) |
| CRM | Odoo 17 + PostgreSQL 15 (Docker) |
| Notifications | WhatsApp (Meta Cloud API / Twilio) + Email (SMTP / Resend / Odoo) — stdlib only |

## 🚀 Démarrage rapide

### 1. Prérequis

- Python 3.11+ avec pip
- Node.js 18+ avec npm
- Docker Desktop (Windows / macOS / Linux)
- Clé API Groq gratuite — [console.groq.com](https://console.groq.com)

### 2. Installation

```bash
git clone <repo>
cd STATIONIA
pip install -r requirements.txt
cd frontend && npm install && cd ..
cp .env.example .env   # remplir GROQ_API_KEY
```

### 3. Ingestion knowledge base

```bash
python -m rag.ingest --force
```

→ génère `data/chroma_db/` avec **137 chunks** issus des **28 fichiers MD**.

### 4. Démarrage Odoo

```bash
docker compose up -d
python scripts/setup_odoo.py
```

→ crée le plan analytique, les 5 étapes CRM et la source UTM « ESTIA Chatbot ».

### 5. Démarrage application

```bash
# Terminal 1 — Backend
uvicorn api.main:app --host 127.0.0.1 --port 8002

# Terminal 2 — Frontend
cd frontend && npm run dev
```

Sur Windows, le script `start.bat` à la racine fait tout d'un coup.

### 6. Accès

| URL | Rôle |
|---|---|
| http://localhost:5173 | ESTIA — interface utilisateur |
| http://localhost:5173/dashboard | Dashboard Station A |
| http://localhost:8069 | Odoo CRM (admin / admin) |
| http://127.0.0.1:8000/docs | OpenAPI Swagger |

## 📁 Structure du projet

```
STATIONIA/
├── api/                          # FastAPI backend
│   ├── main.py                   # /chat /profile /lead
│   └── routes/
│       └── odoo_dashboard.py     # /dashboard/*
├── backend/
│   ├── odoo/                     # Intégration Odoo
│   │   ├── client.py             # Client JSON-RPC
│   │   └── crm.py                # sync_lead + mappings
│   └── notifications/            # WhatsApp + Email (pattern Strategy)
│       ├── base.py               # Interface + dataclasses
│       ├── whatsapp.py           # Meta Cloud API + Twilio
│       ├── email.py              # SMTP + Resend + Odoo Mail
│       ├── templates.py          # Textes FR/AR/Darija
│       └── service.py            # Façade NotificationService
├── rag/                          # Système RAG
│   ├── chain.py                  # Chaîne LangChain
│   ├── retriever.py              # ChromaDB
│   ├── ingest.py                 # Pipeline ingestion
│   └── config.py                 # Modèles + chemins
├── frontend/                     # React + Vite
│   └── src/
│       ├── pages/                # 5 pages
│       └── components/           # AvatarSTIA, MessageBubble, etc.
├── data/
│   ├── knowledge-base/           # 28 fichiers MD curatés
│   └── chroma_db/                # Vector store persistante
├── scripts/                      # setup_odoo*, scrape
├── docker-compose.yml            # Odoo + Postgres
└── start.bat                     # Lanceur Windows
```

## 🌐 Endpoints API

| Method | Endpoint | Description |
|---|---|---|
| GET  | `/health` | Sonde de santé |
| POST | `/chat` | Question RAG multilingue (FR/AR/Darija) |
| POST | `/profile` | Détection profil entrepreneur (JSON strict) |
| POST | `/lead` | Capture candidature → sync Odoo (best-effort) |
| GET  | `/dashboard/stats` | KPIs et agrégats (pôle / programme / mois) |
| GET  | `/dashboard/leads` | Liste leads filtrables (pôle, programme) |
| GET  | `/dashboard/predictions` | Prévisions hebdo + alertes |
| POST | `/dashboard/marketing/message` | Génération marketing IA (Claude) |
| POST | `/dashboard/marketing/send` | Envoi de campagne en masse (WhatsApp / Email) |
| POST | `/crm/stage-changed` | Notification transactionnelle de changement d'étape CRM |

## 📊 Métriques actuelles

- **28** fichiers Markdown sourcés
- **137** chunks indexés ChromaDB
- **12** programmes Station A documentés
- **11** tokens canoniques mappés aux pôles
- **3** langues détectées (FR / Arabe / Darija — graphies arabe + arabizi)
- **5** étapes CRM Odoo (Nouveau lead → Converti)
- **3** pôles analytiques (B2G / B2B-B2C / Twiza)

## 🔐 Variables d'environnement (`.env`)

```dotenv
# Backend Odoo
ODOO_URL=http://localhost:8069
ODOO_DB=stationa
ODOO_USERNAME=admin
ODOO_PASSWORD=admin

# Phase DEV
GROQ_API_KEY=gsk_...               # requis (LLM)

# Phase PROD (optionnel)
ANTHROPIC_API_KEY=sk-ant-...       # marketing IA réel
VOYAGE_API_KEY=pa-...              # embeddings PROD
```

## 🎓 Documentation

Consulter [`ANALYSE_PFE.md`](ANALYSE_PFE.md) pour l'analyse technique complète
(architecture, choix techniques, métriques, perspectives d'évolution,
difficultés rencontrées, bibliographie).

## 📞 Contact

**Sanaa Ammar** — sanaaammar214@gmail.com
**Station A Corporation** — Rabat, Maroc — `communication@stationa.co` — `0630360322`

📋 TODO COMPLET — Par ordre de priorité
🔴 AUJOURD'HUI (critique)
1. Tester les 11 programmes manuellement
Lance chaque scénario dans le chat, note ✅ ou ❌
2. Fix graphiques dashboard
Bandes rouges/vertes sur DashboardPreview.jsx
3. Fix darija RTL → LTR
Texte darija s'affiche à l'envers
4. Login sécurisé dashboard
Empêche l'accès public à /dashboard

🟠 CETTE SEMAINE
5. Témoignages LandingPage
Remplacer la section Dashboard Preview publique
6. Tester email/téléphone dans les leads
Soumettre un lead complet et vérifier dans Odoo
7. Persistance étape CRM
Le changement d'étape doit se sauvegarder dans Odoo
8. Fix réponses AR "je n'ai pas cette info"
Baisser le seuil de similarité RAG

🟡 SEMAINE 2
9. Notifications WhatsApp + Email
Configurer les clés API dans .env
10. Amélioration Power BI
Thème Station A dans Power BI Desktop
11. Historique conversations
Sauvegarder les sessions en base

🟢 SEMAINE 3-4
12. Auth dashboard côté backend
Vrai JWT FastAPI (pas juste frontend)
13. Déploiement production
Railway ou Render + domaine estia.stationa.ma
14. Passer Groq → Claude Sonnet en prod
Configurer ANTHROPIC_API_KEY

🎯 Pour la soutenance — Ce qui DOIT marcher
✅ Chat multilingue FR/AR/Darija
✅ Détection profil après 5 messages
✅ Recommandation du bon programme
✅ Collecte nom → téléphone → email
✅ Formulaire pré-rempli
✅ Lead créé dans Odoo
✅ Dashboard avec tableau Leads
✅ Login sécurisé dashboard
✅ Graphiques sans bandes rouges

Par quoi tu commences ?