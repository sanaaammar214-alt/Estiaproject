# Power BI — Guide de connexion STATIONIA

Station A Corporation · Odoo 17 CRM · PostgreSQL 14+

---

## Sommaire
1. [Prérequis](#1-prérequis)
2. [Exécution des vues SQL](#2-exécution-des-vues-sql)
3. [Installation du connecteur PostgreSQL](#3-installation-du-connecteur-postgresql)
4. [Connexion à PostgreSQL Docker](#4-connexion-à-postgresql-docker)
5. [Import des vues dans Power BI](#5-import-des-vues-dans-power-bi)
6. [Table Calendrier (obligatoire)](#6-table-calendrier-obligatoire)
7. [Import des mesures DAX](#7-import-des-mesures-dax)
8. [Refresh planifié (Power BI Service)](#8-refresh-planifié-power-bi-service)
9. [Layout des 3 pages du rapport](#9-layout-des-3-pages-du-rapport)
10. [Palette de couleurs Station A](#10-palette-de-couleurs-station-a)

---

## 1. Prérequis

| Élément | Version minimale |
|---|---|
| Power BI Desktop | Juillet 2024 ou plus récent |
| Npgsql PostgreSQL ODBC Driver | 64-bit, version 4.0+ |
| Odoo 17 | Fonctionnel (Docker ou natif) |
| PostgreSQL | 14+ (exposé sur port 5432) |

**Vérifier le port Docker :**
```bash
docker ps --format "table {{.Names}}\t{{.Ports}}" | grep odoo
```
Le port PostgreSQL est généralement mappé sur `0.0.0.0:5432->5432/tcp`.

---

## 2. Exécution des vues SQL

Exécuter le fichier `scripts/powerbi_views.sql` sur la base Odoo :

```bash
# Depuis le conteneur Docker Odoo
docker exec -it <nom_conteneur_postgres> \
  psql -U odoo -d stationa -f /scripts/powerbi_views.sql

# Ou depuis l'hôte Windows (si psql installé)
psql -h localhost -p 5432 -U odoo -d stationa -f scripts/powerbi_views.sql
```

> **Note :** remplacez `stationa` par la valeur de `ODOO_DB` dans votre `.env`.

Ce script crée :
- 7 vues read-only (`v_leads_summary`, `v_crm_pipeline`, etc.)
- 2 tables de suivi ESTIA (`stationa_chatbot_sessions`, `stationa_campaign_results`)
- L'utilisateur `powerbi_reader` avec accès SELECT uniquement

**Changer le mot de passe `powerbi_reader` :**
```sql
ALTER ROLE powerbi_reader PASSWORD 'VotreMotDePasseForte2024!';
```

---

## 3. Installation du connecteur PostgreSQL

### Option A — Pilote ODBC Npgsql (recommandé)

1. Télécharger **Npgsql ODBC Driver** (64-bit) depuis npgsql.org.
2. Exécuter l'installeur en tant qu'Administrateur.
3. Dans **ODBC Data Sources (64-bit)** (panneau de configuration Windows) :
   - Ajouter une source DSN Système nommée `StationA_Odoo`.
   - Serveur : `localhost`, Port : `5432`, Base : `stationa`.
   - Login : `powerbi_reader`, Mot de passe : (voir étape 2).
4. Tester la connexion.

### Option B — Connecteur natif Power BI (DirectQuery)

Power BI Desktop intègre un connecteur PostgreSQL natif depuis 2022.  
Aucun pilote ODBC externe nécessaire.

---

## 4. Connexion à PostgreSQL Docker

1. Ouvrir **Power BI Desktop**.
2. Accueil → **Obtenir des données** → **Base de données PostgreSQL**.
3. Renseigner :

| Champ | Valeur |
|---|---|
| Serveur | `localhost` |
| Base de données | `stationa` (valeur de `ODOO_DB`) |
| Mode de connectivité | **Importation** (recommandé) |

4. Cliquer **OK**, puis dans la boîte d'authentification :
   - Sélectionner **Base de données**.
   - Nom d'utilisateur : `powerbi_reader`
   - Mot de passe : (défini lors de l'étape 2)
5. Cliquer **Connexion**.

> Si Odoo tourne sur un serveur distant, remplacer `localhost` par l'IP ou le
> nom d'hôte du serveur et s'assurer que le port 5432 est ouvert dans le pare-feu.

---

## 5. Import des vues dans Power BI

Dans le navigateur de tables qui s'affiche :

1. Développer le schéma `public`.
2. Cocher les 7 vues suivantes :

```
✅ v_leads_summary
✅ v_crm_pipeline
✅ v_leads_by_programme
✅ v_leads_by_source
✅ v_leads_timeline
✅ v_chatbot_sessions
✅ v_campaign_results
```

3. Cliquer **Charger** (ou **Transformer les données** pour prévisualiser).

### Relations à créer (onglet Modèle)

| Table source | Colonne | Table cible | Colonne | Cardinalité |
|---|---|---|---|---|
| v_leads_summary | programme | v_leads_by_programme | programme | N:1 |
| v_leads_summary | stage | v_crm_pipeline | stage_name | N:1 |
| v_leads_timeline | year_month | Calendrier | YYYY-MM* | N:1 |
| v_chatbot_sessions | session_date | Calendrier | Date | N:1 |
| v_campaign_results | campaign_date | Calendrier | Date | N:1 |

> *Ajouter une colonne calculée `YYYY-MM = FORMAT(Calendrier[Date], "YYYY-MM")` dans la table Calendrier.

---

## 6. Table Calendrier (obligatoire)

Les mesures DAX utilisant `DATESMTD`, `PREVIOUSMONTH` et les filtres temporels
**nécessitent** une table de dates continue.

Dans Power BI Desktop → Modélisation → **Nouvelle table** :

```dax
Calendrier =
ADDCOLUMNS(
    CALENDAR(DATE(2023, 1, 1), TODAY()),
    "Année",       YEAR([Date]),
    "Mois Num",    MONTH([Date]),
    "Mois Nom",    FORMAT([Date], "MMMM", "fr-MA"),
    "Semaine",     WEEKNUM([Date], 2),
    "Trimestre",   "T" & QUARTER([Date]),
    "YYYY-MM",     FORMAT([Date], "YYYY-MM"),
    "Jour Sem",    WEEKDAY([Date], 2)
)
```

Puis : onglet **Modélisation** → **Marquer comme table de dates** → colonne `Date`.

---

## 7. Import des mesures DAX

Le fichier `docs/powerbi_measures.dax` contient 34 mesures prêtes à l'emploi.

**Méthode manuelle (recommandée) :**
1. Dans Power BI Desktop, sélectionner la table `v_leads_summary`.
2. Modélisation → **Nouvelle mesure**.
3. Copier-coller chaque bloc DAX depuis le fichier.

**Ordre d'import recommandé** (les mesures référencent d'autres mesures) :
1. `Total Leads`
2. `Leads Gagnés`
3. `Taux de Conversion`
4. `Objectif Conversion`
5. Toutes les autres dans l'ordre du fichier.

---

## 8. Refresh planifié (Power BI Service)

### Publication

1. Power BI Desktop → **Fichier** → **Publier** → choisir votre espace de travail.

### Passerelle de données

PostgreSQL (on-premise / Docker) nécessite une **passerelle de données on-premise** :

1. Télécharger et installer **On-premises data gateway** sur la machine qui héberge Docker.
2. Se connecter avec le compte Power BI Service.
3. Dans Power BI Service → **Paramètres** → **Passerelles** → ajouter la source PostgreSQL avec les mêmes identifiants (`powerbi_reader`).

### Planification du refresh

1. Dans Power BI Service, ouvrir le dataset publié.
2. **Paramètres** → **Planifier l'actualisation**.
3. Activer et choisir la fréquence :
   - Données opérationnelles : toutes les 4–6 heures.
   - Dashboard direction : 1 fois par jour (minuit).

> Le plan Power BI Pro limite à 8 refreshs/jour ; Premium à 48.

---

## 9. Layout des 3 pages du rapport

### Paramètres globaux du rapport

- Taille de page : **16:9** (1280 × 720 px) ou **Widescreen (16:9)**
- Thème JSON : voir [Section 10](#10-palette-de-couleurs-station-a)
- Police : Segoe UI (défaut Power BI)

---

### Page 1 — Vue Générale (KPIs)

```
┌──────────────────────────────────────────────────────────────────┐
│  LOGO STATION A                    [Slicer Période] [Slicer Pôle]│
│  STATIONIA — Vue Générale des Leads ESTIA                        │
├──────────────┬──────────────┬──────────────┬────────────────────-┤
│  KPI CARD    │  KPI CARD    │  KPI CARD    │  KPI CARD           │
│  Total Leads │  Taux conv.  │  Leads/mois  │  Programme #1       │
│  valeur ↑↓%  │  valeur ↑↓%  │  valeur ↑↓%  │  nom + count        │
│  fond #1B4F72│  fond #F39C12│  fond #1B4F72│  fond #F39C12       │
├──────────────────────────┬───────────────────────────────────────┤
│  BAR CHART — Leads       │  DONUT — Répartition par Pôle         │
│  par Programme           │                                       │
│  (horizontal, triée desc)│  B2G ████ 45%  #1B4F72               │
│  Axe X : Total Leads     │  B2B/B2C ███ 38%  #F39C12            │
│  Axe Y : programme       │  Twiza █ 17%  #2E86C1                │
│  Couleur : #1B4F72       │                                       │
│  w=55%  h=35%            │  w=40%  h=35%                         │
├──────────────────────────┴───────────────────────────────────────┤
│  LINE CHART — Évolution temporelle des leads (par semaine)        │
│  Axe X : week_start  |  Axe Y : lead_count                      │
│  Ligne principale #1B4F72 | Zone remplie opacité 20%             │
│  Titre : "Nouveaux leads par semaine"                            │
│  w=60%  h=30%                                                    │
├──────────────────────────────────────────────────────────────────┤
│  MAP — Leads par ville (carte du Maroc)                           │
│  Champ Localisation : city  |  Taille bulle : Total Leads        │
│  Couleur bulle : #F39C12    |  Fond carte : OpenStreetMap        │
│  Note : activer "Bing Maps" dans Options → Sécurité              │
│  w=35%  h=30%   (aligné à droite de la line chart)              │
└──────────────────────────────────────────────────────────────────┘
```

**Visuels et champs :**

| Visuel | Champ Axe/Localisation | Champ Valeur | Mesure |
|---|---|---|---|
| KPI Card 1 | — | — | `Total Leads` + `Évolution MoM %` |
| KPI Card 2 | — | — | `Taux de Conversion %` + `Écart vs Objectif` |
| KPI Card 3 | — | — | `Leads Ce Mois` + `Δ Leads MoM` |
| KPI Card 4 | — | — | `Top Programme` + `Top Programme Leads` |
| Bar Chart | programme (Y) | `Total Leads` (X) | — |
| Donut | pole (Légende) | `Total Leads` (Valeurs) | — |
| Line Chart | week_start (X) | lead_count (Y) | — |
| Map | city (Localisation) | `Total Leads` (Taille) | — |

**Slicers (haut de page) :**
- Slicer 1 : `Calendrier[Date]` → style "Entre" (plage de dates)
- Slicer 2 : `v_leads_summary[pole]` → style "Liste" (B2G / B2B/B2C / Twiza)

---

### Page 2 — Pipeline CRM

```
┌──────────────────────────────────────────────────────────────────┐
│  LOGO    Pipeline CRM — Leads ESTIA      [Slicer Programme]      │
├──────────────────────────────┬───────────────────────────────────┤
│  FUNNEL CHART                │  GAUGE — Taux de conversion        │
│  Leads par étape CRM         │  vs objectif 30 %                  │
│                              │                                   │
│  ████████████ Nouveau lead   │      [  ●━━━━━━━━○  ]            │
│  ████████ Qualifié           │  Valeur  : Taux de Conversion     │
│  ██████ En traitement        │  Cible   : Objectif Conversion    │
│  ████ Inscrit                │  Min : 0%  Max : 100%             │
│  ██ Converti                 │  Couleur aiguille : #F39C12       │
│                              │                                   │
│  Catégorie : stage_name      │  w=35%  h=35%                    │
│  Valeurs   : lead_count      │                                   │
│  Couleur   : #1B4F72→#F39C12 │                                   │
│  w=55%  h=40%                │                                   │
├──────────────────────────────┴───────────────────────────────────┤
│  TABLE — Top 10 leads récents                                     │
│  Colonnes : Nom | Programme | Pôle | Ville | Date | Étape | Prob │
│  Source   : v_leads_summary  (trié par create_date desc, Top 10) │
│  Style    : Alternance de lignes #F8F9FA / blanc                  │
│  En-tête  : fond #1B4F72 · texte blanc                          │
│  w=55%  h=35%                                                    │
├──────────────────────────────────────────────────────────────────┤
│  BAR CHART — Taux de conversion par source UTM                    │
│  Axe X  : utm_source   |  Axe Y : taux_conversion_pct           │
│  Ligne de référence à 30 % (rouge pointillé)                     │
│  Couleur barres : #F39C12                                        │
│  Source : v_leads_by_source                                      │
│  w=40%  h=35%   (aligné à droite de la table)                   │
└──────────────────────────────────────────────────────────────────┘
```

**Visuels et champs :**

| Visuel | Champ Catégorie | Champ Valeur | Tri |
|---|---|---|---|
| Funnel | stage_name | lead_count | stage_order ASC |
| Gauge | — | `Taux de Conversion` / `Objectif Conversion` | — |
| Table | — | partner_name, programme, pole, city, create_date, stage, probability | create_date DESC |
| Bar Chart | utm_source | taux_conversion_pct | total_leads DESC |

**Slicer :**
- `v_leads_summary[programme]` → style "Liste déroulante"

**Ligne de référence (bar chart) :**
Ajouter via Analytics pane → Ligne constante → Valeur = 30, Couleur = rouge.

---

### Page 3 — Chatbot & Campagnes

```
┌──────────────────────────────────────────────────────────────────┐
│  LOGO    Chatbot ESTIA & Campagnes Marketing    [Slicer Langue]  │
├──────────────┬──────────────┬──────────────────────────-─────────┤
│  KPI CARD    │  KPI CARD    │  KPI CARD                         │
│  Sessions    │  Langue      │  Avg Messages/Session              │
│  Totales     │  Majoritaire │                                    │
│  fond #1B4F72│  fond #F39C12│  fond #1B4F72                    │
├──────────────┴──────────────┴───────────────────────────────────┤
│  DONUT — Répartition des langues     │  LINE CHART — Volume      │
│                                      │  journalier chatbot       │
│  Français  ████ 55%  #1B4F72        │                           │
│  Darija    ███  30%  #F39C12        │  Axe X : session_date     │
│  Arabe     ██   15%  #2E86C1        │  Axe Y : session_count    │
│                                      │  Couleur : #1B4F72        │
│  Légende : language                  │                           │
│  Valeurs  : Sessions Totales         │  w=55%  h=30%            │
│  w=35%  h=30%                       │                           │
├──────────────────────────────────────┴───────────────────────────┤
│  TABLE — Résultats des campagnes marketing                        │
│  Colonnes : Campagne | Canal | Programme | Date | Destinataires  │
│             Envoyés | Échecs | Taux Envoi %                      │
│  Source   : v_campaign_results                                   │
│  Barre de données sur "Taux Envoi %" (couleur : #F39C12)        │
│  En-tête  : fond #1B4F72 · texte blanc                          │
│  w=100%  h=35%                                                   │
└──────────────────────────────────────────────────────────────────┘
```

**Visuels et champs :**

| Visuel | Champ | Mesure |
|---|---|---|
| KPI Card 1 | — | `Sessions Totales` |
| KPI Card 2 | — | `Langue Majoritaire` |
| KPI Card 3 | — | `Avg Messages par Session` |
| Donut | language (Légende) | `Sessions Totales` (Valeurs) |
| Line Chart | session_date (X) | session_count (Y) |
| Table | campaign_name, canal, programme, campaign_date, total_recipients, sent_count, failed_count | taux_envoi_pct |

**Slicer :**
- `v_chatbot_sessions[language]` → style "Liste" (fr / ar / darija)

> **Note :** La table `v_chatbot_sessions` retourne des données vides jusqu'à
> ce que la persistence des sessions soit activée dans FastAPI (`/chat`).
> Voir la section TODO du fichier `api/main.py`.

---

## 10. Palette de couleurs Station A

Importer le thème JSON directement dans Power BI Desktop :
**Vue** → **Thèmes** → **Parcourir les thèmes** → coller le fichier ci-dessous.

Créer `docs/stationa_theme.json` :

```json
{
  "name": "Station A",
  "dataColors": [
    "#1B4F72",
    "#F39C12",
    "#2E86C1",
    "#D4AC0D",
    "#1A5276",
    "#D35400",
    "#117A65",
    "#6C3483"
  ],
  "background": "#F8F9FA",
  "foreground": "#1B4F72",
  "tableAccent": "#F39C12",
  "visualStyles": {
    "*": {
      "*": {
        "fontFamily": [{ "value": "Segoe UI" }]
      }
    },
    "card": {
      "*": {
        "dataLabel": [{ "fontSize": 28, "fontBold": true }],
        "categoryLabel": [{ "show": true }]
      }
    }
  }
}
```

### Codes couleur de référence

| Usage | Hex | RGB |
|---|---|---|
| Couleur primaire (bleu Station A) | `#1B4F72` | 27, 79, 114 |
| Couleur accent (orange) | `#F39C12` | 243, 156, 18 |
| Fond global | `#F8F9FA` | 248, 249, 250 |
| Bleu secondaire | `#2E86C1` | 46, 134, 193 |
| Texte en-tête tableau | `#FFFFFF` | 255, 255, 255 |
| Ligne de référence danger | `#E74C3C` | 231, 76, 60 |
