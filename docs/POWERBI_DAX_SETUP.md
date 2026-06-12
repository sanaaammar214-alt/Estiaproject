# STATIONIA — Configuration Power BI : DAX & Modèle de données

Station A Corporation · Guide complet · Toutes instructions en français

> **Prérequis :** Les 7 CSV ont été importés via `scripts/export_sample_csv.py`
> et chargés dans Power BI Desktop (voir `docs/POWERBI_IMPORT_GUIDE.md`).
> Chaque table a été renommée avec le nom exact de la vue (ex. `v_leads_summary`).

---

## Sommaire

1. [Table Calendrier](#1--table-calendrier)
2. [Relations — Modèle de données](#2--relations--modèle-de-données)
3. [Mesures DAX](#3--mesures-dax)
4. [Thème Station A](#4--thème-station-a)
5. [Mise en page des 3 rapports](#5--mise-en-page-des-3-rapports)

---

## 1 · Table Calendrier

### 1.1 Créer la table

**Chemin :** `Accueil → Modélisation → Nouvelle table`

Coller l'expression suivante **telle quelle** :

```dax
Calendrier = CALENDAR(DATE(2024,1,1), DATE(2026,12,31))
```

> Cela génère une ligne par jour du 01/01/2024 au 31/12/2026
> (1 096 lignes). La colonne générée s'appelle automatiquement `Date`.

---

### 1.2 Ajouter les colonnes calculées

Pour chaque colonne ci-dessous :
**Outils de table → Nouvelle colonne** (la table `Calendrier` doit être sélectionnée).

**Colonne 1 — Année**
```dax
Année = YEAR(Calendrier[Date])
```

**Colonne 2 — Mois** *(numéro 1–12, utile pour le tri)*
```dax
Mois = MONTH(Calendrier[Date])
```

**Colonne 3 — NomMois** *(libellé français, ex. « Janvier »)*
```dax
NomMois = FORMAT(Calendrier[Date], "MMMM", "fr-FR")
```

> ⚠️ **Tri alphabétique :** `NomMois` est du texte — Power BI le trierait
> alphabétiquement. Corriger le tri :
> sélectionner la colonne `NomMois` → **Outils de colonne → Trier par colonne → Mois**.

**Colonne 4 — Semaine** *(numéro de semaine ISO)*
```dax
Semaine = WEEKNUM(Calendrier[Date], 2)
```

**Colonne 5 — YYYY-MM** *(jointure avec v_leads_timeline)*
```dax
YYYY-MM = FORMAT(Calendrier[Date], "YYYY-MM")
```

**Colonne 6 — Trimestre**
```dax
Trimestre = "T" & QUARTER(Calendrier[Date])
```

---

### 1.3 Marquer comme table de dates

1. Sélectionner la table `Calendrier` dans le volet **Données**.
2. **Outils de table → Marquer comme table de dates**.
3. Choisir la colonne `Date`.
4. Cliquer **OK**.

> Sans cette étape, les fonctions **Time Intelligence** (`DATESMTD`,
> `PREVIOUSMONTH`, `SAMEPERIODLASTYEAR`) ne fonctionneront pas.

---

## 2 · Relations — Modèle de données

### 2.1 Schéma ASCII du modèle final

```
┌────────────────────────────────────────────────────────────────────────────┐
│                          MODÈLE DE DONNÉES STATIONIA                       │
└────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────┐           ┌──────────────────────────┐
│    v_leads_summary      │           │       Calendrier  ★      │
│─────────────────────────│  N ──► 1  │──────────────────────────│
│ lead_id (PK)            │───────────│ Date  (PK)               │
│ partner_name            │           │ Année                    │
│ partner_email           │           │ Mois                     │
│ partner_phone           │           │ NomMois                  │
│ programme ──────────────┼──┐        │ Semaine                  │
│ pole                    │  │        │ YYYY-MM                  │
│ source                  │  │        │ Trimestre                │
│ stage                   │  │        └────────────┬─────────────┘
│ city                    │  │                     │ 1
│ create_date ────────────┼──┼──── N:1 ────────────┘
│ probability             │  │                     │ 1
│ won   (bool)            │  │                     │
│ lost  (bool)            │  │    ┌────────────────┴──────────────┐
└─────────────────────────┘  │    │      v_leads_timeline         │
                              │    │───────────────────────────────│
             N:1 ◄────────────┼────│ week_start  N ──► 1 (Date)   │
                              │    │ month_name                   │
┌─────────────────────────┐  │    │ year                         │
│  v_leads_by_programme   │  │    │ lead_count                   │
│─────────────────────────│  │    │ won_count                    │
│ programme  (PK) ◄───────┼──┘    └───────────────────────────────┘
│ pole                    │
│ lead_count              │       ┌───────────────────────────────┐
│ won_count               │       │     v_campaign_results        │
│ conversion_rate         │       │───────────────────────────────│
└─────────────────────────┘       │ campaign_name                 │
                                  │ programme                     │
┌─────────────────────────┐       │ send_date  N ──► 1 (Date)    │──► Calendrier
│  v_leads_by_source      │       │ total_sent                    │
│─────────────────────────│       │ opened                        │
│ source      (PK)        │       │ clicked                       │
│ lead_count              │       │ converted                     │
│ won_count               │       │ channel                       │
│ conversion_rate         │       │ open_rate                     │
└─────────────────────────┘       │ click_rate                    │
                                  │ conversion_rate               │
┌─────────────────────────┐       └───────────────────────────────┘
│   v_chatbot_sessions    │
│─────────────────────────│       ★ = Table de dates marquée
│ session_id  (PK)        │
│ language                │
│ detected_programme      │
│ session_date            │
│ message_count           │
│ city                    │
└─────────────────────────┘
```

---

### 2.2 Créer les relations — instructions étape par étape

**Accéder à la vue Modèle :**
Cliquer sur l'icône **Modèle** dans le volet de gauche
(icône de diagramme entrelacé, 3ᵉ icône).

---

#### Relation 1 — v_leads_summary[create_date] → Calendrier[Date]

1. Repérer les tables `v_leads_summary` et `Calendrier` dans le diagramme.
2. **Cliquer et maintenir** la colonne `create_date` dans `v_leads_summary`.
3. **Faire glisser** jusqu'à la colonne `Date` dans `Calendrier`.
4. La boîte de dialogue **Modifier la relation** s'ouvre — vérifier :
   - Table 1 : `v_leads_summary` · Colonne : `create_date`
   - Table 2 : `Calendrier`       · Colonne : `Date`
   - Cardinalité : **Plusieurs à un (\*:1)**
   - Direction du filtre croisé : **Unique** (de Calendrier vers v_leads_summary)
   - ✅ Cocher **Rendre cette relation active**
5. Cliquer **OK**.

---

#### Relation 2 — v_leads_timeline[week_start] → Calendrier[Date]

> ⚠️ `week_start` est au format texte `YYYY-MM-DD` dans le CSV.
> Avant de créer la relation, convertir la colonne en type **Date** :
> **Transformer les données → Power Query → sélectionner `week_start` → Type : Date → Fermer et appliquer.**

1. Faire glisser `v_leads_timeline[week_start]` vers `Calendrier[Date]`.
2. Cardinalité : **Plusieurs à un (\*:1)**.
3. Direction du filtre croisé : **Unique**.
4. Cliquer **OK**.

---

#### Relation 3 — v_campaign_results[send_date] → Calendrier[Date]

> Même remarque : convertir `send_date` en type **Date** dans Power Query si nécessaire.

1. Faire glisser `v_campaign_results[send_date]` vers `Calendrier[Date]`.
2. Cardinalité : **Plusieurs à un (\*:1)**.
3. Direction du filtre croisé : **Unique**.
4. Cliquer **OK**.

---

#### Relation 4 — v_leads_summary[programme] → v_leads_by_programme[programme]

1. Faire glisser `v_leads_summary[programme]` vers `v_leads_by_programme[programme]`.
2. Cardinalité : **Plusieurs à un (\*:1)**.
3. Direction du filtre croisé : **Unique** (de v_leads_by_programme vers v_leads_summary).
4. Cliquer **OK**.

---

### 2.3 Vérification

Dans la vue **Modèle**, chaque relation active s'affiche comme une ligne **continue**.
Une relation inactive s'affiche en **pointillés** — vérifier qu'aucune relation n'est inactive.

---

## 3 · Mesures DAX

### Comment créer une mesure

1. Dans le volet **Données**, sélectionner la table dans laquelle ranger la mesure
   (ex. `v_leads_summary` pour les mesures KPI).
2. **Outils de table → Nouvelle mesure** (ou clic droit sur la table → **Nouvelle mesure**).
3. Coller l'expression DAX.
4. Appuyer sur **Entrée** ou cliquer sur la coche ✓.

> 💡 **Organiser par table :**
> - Mesures KPI → table `v_leads_summary`
> - Mesures chatbot → table `v_chatbot_sessions`
> - Mesures campagnes → table `v_campaign_results`

---

### 3.1 KPIs de base

```dax
Total Leads = COUNTROWS(v_leads_summary)
```

```dax
Leads Gagnés =
COUNTROWS(
    FILTER(v_leads_summary, v_leads_summary[won] = TRUE())
)
```

```dax
Leads Perdus =
COUNTROWS(
    FILTER(v_leads_summary, v_leads_summary[lost] = TRUE())
)
```

```dax
Leads En Cours =
COUNTROWS(
    FILTER(
        v_leads_summary,
        NOT(v_leads_summary[won]) && NOT(v_leads_summary[lost])
    )
)
```

```dax
Taux de Conversion =
DIVIDE([Leads Gagnés], [Total Leads], 0)
```

```dax
Taux de Conversion % =
FORMAT([Taux de Conversion], "0.0%")
```

```dax
Objectif Conversion = 0.30
```

```dax
Écart vs Objectif =
[Taux de Conversion] - [Objectif Conversion]
```

```dax
Statut Objectif =
SWITCH(
    TRUE(),
    [Taux de Conversion] >= [Objectif Conversion],       "Atteint",
    [Taux de Conversion] >= [Objectif Conversion] * 0.7, "En bonne voie",
    "En retard"
)
```

---

### 3.2 Mesures temporelles

> ⚠️ Ces mesures nécessitent que `Calendrier` soit **marquée comme table de dates** (étape 1.3).

```dax
Leads Ce Mois =
CALCULATE([Total Leads], DATESMTD(Calendrier[Date]))
```

```dax
Leads Mois Précédent =
CALCULATE([Total Leads], PREVIOUSMONTH(Calendrier[Date]))
```

```dax
Δ Leads MoM =
[Leads Ce Mois] - [Leads Mois Précédent]
```

```dax
Évolution MoM % =
DIVIDE(
    [Leads Ce Mois] - [Leads Mois Précédent],
    [Leads Mois Précédent],
    BLANK()
)
```

```dax
Leads Cette Semaine =
CALCULATE(
    [Total Leads],
    FILTER(
        ALL(Calendrier),
        Calendrier[Semaine] = WEEKNUM(TODAY(), 2)
            && Calendrier[Année] = YEAR(TODAY())
    )
)
```

```dax
Leads Semaine Précédente =
CALCULATE(
    [Total Leads],
    FILTER(
        ALL(Calendrier),
        Calendrier[Semaine] = WEEKNUM(TODAY(), 2) - 1
            && Calendrier[Année] = YEAR(TODAY())
    )
)
```

```dax
Évolution WoW % =
DIVIDE(
    [Leads Cette Semaine] - [Leads Semaine Précédente],
    [Leads Semaine Précédente],
    BLANK()
)
```

```dax
Leads Cumul Année =
CALCULATE([Total Leads], DATESYTD(Calendrier[Date]))
```

```dax
Leads Même Période An Dernier =
CALCULATE([Total Leads], SAMEPERIODLASTYEAR(Calendrier[Date]))
```

```dax
Évolution YoY % =
DIVIDE(
    [Leads Ce Mois] - [Leads Même Période An Dernier],
    [Leads Même Période An Dernier],
    BLANK()
)
```

---

### 3.3 Mesures par segment

```dax
Top Programme =
CALCULATE(
    FIRSTNONBLANK(v_leads_summary[programme], 1),
    TOPN(1, VALUES(v_leads_summary[programme]), [Total Leads], DESC)
)
```

```dax
Top Programme Leads =
CALCULATE(
    [Total Leads],
    TOPN(1, VALUES(v_leads_summary[programme]), [Total Leads], DESC)
)
```

```dax
Leads B2C =
CALCULATE([Total Leads], v_leads_summary[pole] = "B2C")
```

```dax
Leads B2B =
CALCULATE([Total Leads], v_leads_summary[pole] = "B2B")
```

```dax
Leads B2G =
CALCULATE([Total Leads], v_leads_summary[pole] = "B2G")
```

```dax
Part B2C % =
DIVIDE([Leads B2C], [Total Leads], 0)
```

```dax
Part B2B % =
DIVIDE([Leads B2B], [Total Leads], 0)
```

```dax
Part B2G % =
DIVIDE([Leads B2G], [Total Leads], 0)
```

```dax
Taux Conversion B2C =
CALCULATE([Taux de Conversion], v_leads_summary[pole] = "B2C")
```

```dax
Taux Conversion B2B =
CALCULATE([Taux de Conversion], v_leads_summary[pole] = "B2B")
```

```dax
Taux Conversion B2G =
CALCULATE([Taux de Conversion], v_leads_summary[pole] = "B2G")
```

---

### 3.4 Mesures chatbot

> Rattacher ces mesures à la table `v_chatbot_sessions`.

```dax
Total Sessions =
COUNTROWS(v_chatbot_sessions)
```

```dax
Sessions Français =
CALCULATE([Total Sessions], v_chatbot_sessions[language] = "fr")
```

```dax
Sessions Arabe =
CALCULATE([Total Sessions], v_chatbot_sessions[language] = "ar")
```

```dax
Sessions Darija =
CALCULATE([Total Sessions], v_chatbot_sessions[language] = "darija")
```

```dax
Part Français % =
DIVIDE([Sessions Français], [Total Sessions], 0)
```

```dax
Part Arabe % =
DIVIDE([Sessions Arabe], [Total Sessions], 0)
```

```dax
Part Darija % =
DIVIDE([Sessions Darija], [Total Sessions], 0)
```

```dax
Avg Messages Session =
AVERAGE(v_chatbot_sessions[message_count])
```

```dax
Langue Majoritaire =
CALCULATE(
    FIRSTNONBLANK(v_chatbot_sessions[language], 1),
    TOPN(1, VALUES(v_chatbot_sessions[language]), [Total Sessions], DESC)
)
```

---

### 3.5 Mesures campagnes

> Rattacher ces mesures à la table `v_campaign_results`.

```dax
Total Envois =
SUM(v_campaign_results[total_sent])
```

```dax
Total Ouverts =
SUM(v_campaign_results[opened])
```

```dax
Total Clics =
SUM(v_campaign_results[clicked])
```

```dax
Total Convertis Campagne =
SUM(v_campaign_results[converted])
```

```dax
Taux Ouverture Moyen =
AVERAGE(v_campaign_results[open_rate])
```

```dax
Taux Clic Moyen =
AVERAGE(v_campaign_results[click_rate])
```

```dax
Taux Conversion Campagne =
AVERAGE(v_campaign_results[conversion_rate])
```

```dax
Campagnes Totales =
DISTINCTCOUNT(v_campaign_results[campaign_name])
```

```dax
Meilleure Campagne =
CALCULATE(
    FIRSTNONBLANK(v_campaign_results[campaign_name], 1),
    TOPN(1, VALUES(v_campaign_results[campaign_name]), [Total Convertis Campagne], DESC)
)
```

---

### 3.6 Formatage et affichage

```dax
Valeur KPI Leads =
IF(
    [Total Leads] >= 1000,
    FORMAT([Total Leads] / 1000, "0.0") & "k",
    FORMAT([Total Leads], "#,0")
)
```

```dax
Tendance MoM Label =
VAR pct = [Évolution MoM %]
RETURN
    IF(
        ISBLANK(pct), "—",
        IF(pct > 0, "▲ " & FORMAT(pct, "0%"), "▼ " & FORMAT(ABS(pct), "0%"))
    )
```

```dax
Statut Conversion Couleur =
SWITCH(
    TRUE(),
    [Taux de Conversion] >= 0.30, "#1D9E75",
    [Taux de Conversion] >= 0.20, "#F39C12",
    "#f87171"
)
```

---

### 3.7 Ordre d'import recommandé

Créer les mesures **dans cet ordre** pour respecter les dépendances :

```
Niveau 1 (aucune dépendance)
  ├── Total Leads
  ├── Leads Gagnés
  ├── Leads Perdus
  ├── Leads En Cours
  ├── Objectif Conversion
  ├── Total Sessions
  ├── Total Envois
  └── Campagnes Totales

Niveau 2 (dépend du niveau 1)
  ├── Taux de Conversion         ← dépend de [Leads Gagnés] + [Total Leads]
  ├── Leads Ce Mois
  ├── Leads Mois Précédent
  ├── Leads Cette Semaine
  ├── Leads Semaine Précédente
  ├── Leads B2C / B2B / B2G
  ├── Sessions Français / Arabe / Darija
  └── Avg Messages Session

Niveau 3 (dépend du niveau 2)
  ├── Taux de Conversion %       ← dépend de [Taux de Conversion]
  ├── Écart vs Objectif
  ├── Statut Objectif
  ├── Évolution MoM %
  ├── Évolution WoW %
  ├── Part B2C/B2B/B2G %
  ├── Taux Conversion B2C/B2B/B2G
  └── Langue Majoritaire

Niveau 4 (dépend du niveau 3)
  ├── Tendance MoM Label
  ├── Statut Conversion Couleur
  ├── Top Programme
  └── Meilleure Campagne
```

---

## 4 · Thème Station A

### 4.1 Importer dans Power BI

1. Le fichier `docs/stationia_theme.json` est prêt à l'emploi.
2. Dans Power BI Desktop : **Vue → Thèmes → Parcourir les thèmes**.
3. Naviguer vers `docs/stationia_theme.json` → **Ouvrir**.
4. Confirmer l'application sur tout le rapport.

### 4.2 Palette de référence

| Rôle | Hex | Utilisation |
|---|---|---|
| Bleu Station A (primaire) | `#1B4F72` | Barres série 1, en-têtes tableaux, texte titre |
| Orange accent | `#F39C12` | Barres série 2, KPI accent, tableAccent |
| Vert succès | `#1D9E75` | Barres série 3, badges "Gagné" |
| Violet | `#7F77DD` | Barres série 4, 4ᵉ segment |
| Rose | `#D4537E` | Barres série 5 |
| Bleu clair | `#378ADD` | Barres série 6, liens |
| Fond global | `#F8F9FA` | Canvas, arrière-plan cartes |
| Danger | `#f87171` | Badges "Perdu", alertes |
| Succès vert | `#4ade80` | Badges "Gagné", indicateurs positifs |

---

## 5 · Mise en page des 3 rapports

### Paramètres globaux

| Paramètre | Valeur |
|---|---|
| Taille page | 16:9 — 1 280 × 720 px |
| Police | Segoe UI |
| Thème | stationia_theme.json |
| Fond canvas | `#F8F9FA` |
| Couleur en-tête tableaux | Texte blanc / fond `#1B4F72` |

---

### Page 1 — Vue générale

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  LOGO STATION A              [Slicer Période ▼]  [Slicer Pôle ▼]  🔄       │
│  STATIONIA Analytics — Vue Générale                                          │
├──────────────────┬──────────────────┬──────────────────┬────────────────────┤
│   [KPI CARD]     │   [KPI CARD]     │   [KPI CARD]     │   [KPI CARD]       │
│  Total Leads     │  Taux Conv.      │  Sessions        │  Top Programme     │
│  Mesure:         │  Mesure:         │  Mesure:         │  Mesure:           │
│  Total Leads     │  Taux Conv %     │  Total Sessions  │  Top Programme     │
│  Tendance:       │  Réf: 30 %       │  Tendance:       │  Accent orange     │
│  Évolution MoM % │  Couleur: vert   │  — (mock)        │  (bordure gauche)  │
│  w=24% h=18%     │  si ≥ 30 %       │  w=24% h=18%     │  w=24% h=18%       │
├──────────────────┴──────────────────┼──────────────────┴────────────────────┤
│  [GRAPHIQUE EN BARRES GROUPÉES]     │  [GRAPHIQUE EN ANNEAU]                 │
│  Titre : Leads par programme        │  Titre : Répartition par pôle          │
│  Type  : Graphique à barres         │  Type  : Graphique en anneau           │
│  Axe Y : programme                  │  Légende : pole                        │
│  Valeur: Total Leads                │  Valeurs : Total Leads                 │
│  Couleur: par série (#1B4F72, etc.) │  Couleurs: B2C=#F39C12                 │
│  Tri   : décroissant                │            B2B=#378ADD                 │
│  w=58% h=38%                        │            B2G=#1D9E75                 │
│                                     │  Étiquettes: % + nom                   │
│                                     │  w=36% h=38%                           │
├─────────────────────────────────────┼────────────────────────────────────────┤
│  [GRAPHIQUE EN COURBES]             │  [TABLE — Top 10 leads récents]        │
│  Titre : Évolution temporelle       │  Titre : Leads récents                 │
│  Type  : Graphique en courbes       │  Colonnes :                            │
│  Axe X : NomMois (Calendrier)       │    partner_name  — Nom                 │
│  Valeur: Total Leads                │    programme     — Programme           │
│  Ligne : #1B4F72, épaisseur 2px     │    stage         — Statut              │
│  Zone  : dégradé bleu 20% opacité  │    city          — Ville               │
│  Ligne réf. : Objectif Conversion   │    create_date   — Date                │
│  w=58% h=36%                        │  Style: alt. gris / blanc              │
│                                     │  En-tête: #1B4F72 fond blanc           │
│                                     │  Tri: create_date DESC                 │
│                                     │  Filtre Top N: 10                      │
│                                     │  w=36% h=36%                           │
└─────────────────────────────────────┴────────────────────────────────────────┘

SLICERS (barre du haut)
  Slicer 1 : Calendrier[Date]     → style « Entre » (plage de dates)
  Slicer 2 : v_leads_summary[pole] → style « Liste » (B2C / B2B / B2G)
```

**Détail des visuels — Page 1**

| # | Type Power BI | Champ Axe/Légende | Champ Valeur | Mesure |
|---|---|---|---|---|
| 1 | Carte KPI | — | — | `Total Leads` + `Évolution MoM %` |
| 2 | Carte KPI | — | — | `Taux de Conversion %` + `Écart vs Objectif` |
| 3 | Carte KPI | — | — | `Total Sessions` |
| 4 | Carte KPI | — | — | `Top Programme` |
| 5 | Graphique à barres | programme (Axe Y) | `Total Leads` (Axe X) | — |
| 6 | Graphique en anneau | pole (Légende) | `Total Leads` (Valeurs) | — |
| 7 | Graphique en courbes | NomMois (Axe X) | `Total Leads` (Valeurs) | — |
| 8 | Table | — | partner_name, programme, stage, city, create_date | — |

---

### Page 2 — Pipeline CRM

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  LOGO   Pipeline CRM — Leads ESTIA         [Slicer Programme ▼]             │
├─────────────────────────────────┬────────────────────────────────────────────┤
│  [ENTONNOIR / FUNNEL]           │  [JAUGE]                                   │
│  Titre : Leads par étape        │  Titre : Taux de conversion vs objectif    │
│  Type  : Graphique en entonnoir │  Type  : Jauge                             │
│  Catég.: stage_name             │  Valeur : Taux de Conversion               │
│  Valeur: lead_count             │  Cible  : Objectif Conversion (0,30)       │
│  Couleur: dégradé #1B4F72→      │  Min : 0  Max : 1                          │
│           #F39C12               │  Couleur aiguille : #F39C12                │
│  Ordre : séquence CRM           │  Couleur zone cible : #1D9E75              │
│  w=38% h=44%                    │  w=28% h=44%                               │
│                                 ├────────────────────────────────────────────┤
│                                 │  [CARTE KPI] Prévision S+1                 │
│                                 │  Valeur : (calculée sur tendance)          │
│                                 │  w=28% h=18%                               │
├─────────────────────────────────┴────────────────────────────────────────────┤
│  [GRAPHIQUE EN BARRES GROUPÉES — Conversion par source]                      │
│  Type   : Graphique en barres verticales                                     │
│  Axe X  : source (table v_leads_by_source)                                   │
│  Valeurs: lead_count (série 1 #1B4F72) + won_count (série 2 #1D9E75)        │
│  Ligne de référence constante : 0,30 (rouge #f87171, pointillés)            │
│  w=100% h=28%                                                                │
├──────────────────────────────────────────────────────────────────────────────┤
│  [TABLE — Détail complet des leads]                                          │
│  Source : v_leads_summary                                                    │
│  Colonnes : lead_id | partner_name | programme | pole | source | stage       │
│             city | create_date | probability | won | lost                    │
│  Tri par défaut : create_date DESC                                           │
│  Style : lignes alternées, en-tête fond #1B4F72                              │
│  w=100% h=22%                                                                │
└──────────────────────────────────────────────────────────────────────────────┘

SLICER
  Slicer : v_leads_summary[programme] → style « Liste déroulante »
```

**Détail des visuels — Page 2**

| # | Type Power BI | Champ | Mesure / Valeur |
|---|---|---|---|
| 1 | Entonnoir | stage_name (Groupe) | lead_count (Valeur) |
| 2 | Jauge | — | `Taux de Conversion` / `Objectif Conversion` |
| 3 | Carte KPI | — | `Top Programme Leads` |
| 4 | Barres verticales | source (Axe X) | lead_count + won_count |
| 5 | Table | Toutes colonnes v_leads_summary | — |

> **Ligne de référence (bar chart) :**
> Onglet **Analytique** du visuel → **Ligne constante** → Valeur = `0,3` → Couleur rouge.

---

### Page 3 — Chatbot & Campagnes

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  LOGO   Chatbot ESTIA & Campagnes              [Slicer Langue ▼]            │
├──────────────┬──────────────────┬──────────────────────────────────────────-┤
│ [KPI CARD]   │  [KPI CARD]      │  [KPI CARD]                               │
│ Total        │  Langue          │  Avg messages                             │
│ Sessions     │  Majoritaire     │  / session                                │
│ Mesure:      │  Mesure:         │  Mesure:                                  │
│ Total Session│  Langue Majori.  │  Avg Messages Session                     │
│ w=22% h=18%  │  w=22% h=18%    │  w=22% h=18%                              │
├──────────────┴──────────────────┴──────────────────────────────────────────-┤
│  [GRAPHIQUE EN ANNEAU — Langues]   │  [GRAPHIQUE EN COURBES — Vol. journalier]│
│  Titre : Répartition des langues   │  Titre : Volume journalier chatbot      │
│  Légende : language                │  Axe X : session_date                  │
│  Valeurs : Total Sessions          │  Valeur : Total Sessions               │
│  Couleurs:                         │  Type de courbe : lisse                │
│    fr     → #378ADD                │  Couleur : #1B4F72                     │
│    ar     → #F39C12                │  Zone    : dégradé #1B4F72 20%         │
│    darija → #1D9E75                │  Marqueurs : points #F39C12            │
│  Étiquettes : % + nom langue       │  w=52% h=36%                           │
│  w=38% h=36%                       │                                         │
├────────────────────────────────────┴─────────────────────────────────────────┤
│  [GRAPHIQUE EN BARRES GROUPÉES — Résultats campagnes]                        │
│  Titre  : Performances des campagnes                                         │
│  Axe X  : campaign_name                                                      │
│  Valeurs: opened (#1B4F72) | clicked (#F39C12) | converted (#1D9E75)        │
│  Tri    : converted DESC                                                     │
│  w=100% h=28%                                                                │
├──────────────────────────────────────────────────────────────────────────────┤
│  [TABLE — Détail campagnes]                                                  │
│  Source : v_campaign_results                                                 │
│  Colonnes : campaign_name | programme | channel | send_date | total_sent    │
│             opened | clicked | converted | open_rate | conversion_rate       │
│  Mise en forme conditionnelle sur open_rate :                                │
│    barre de données couleur #F39C12, fond transparent                        │
│  Tri par défaut : converted DESC                                             │
│  w=100% h=22%                                                                │
└──────────────────────────────────────────────────────────────────────────────┘

SLICER
  Slicer : v_chatbot_sessions[language] → style « Liste » (fr / ar / darija)
```

**Détail des visuels — Page 3**

| # | Type Power BI | Champ | Mesure / Valeur |
|---|---|---|---|
| 1 | Carte KPI | — | `Total Sessions` |
| 2 | Carte KPI | — | `Langue Majoritaire` |
| 3 | Carte KPI | — | `Avg Messages Session` |
| 4 | Anneau | language (Légende) | `Total Sessions` (Valeurs) |
| 5 | Courbes | session_date (Axe X) | `Total Sessions` (Valeurs) |
| 6 | Barres groupées | campaign_name (Axe X) | opened + clicked + converted |
| 7 | Table | Toutes colonnes v_campaign_results | — |

> **Mise en forme conditionnelle (table campagnes) :**
> Sélectionner la colonne `open_rate` → **Mise en forme → Barres de données** →
> Couleur maximale `#F39C12` → Appliquer.

---

## Annexe — Raccourcis Power BI Desktop utiles

| Action | Raccourci |
|---|---|
| Nouvelle mesure | `Alt + N` (dans le volet Données) |
| Nouvelle colonne calculée | `Alt + C` |
| Vue Modèle | `Ctrl + Alt + 2` |
| Vue Rapport | `Ctrl + Alt + 1` |
| Actualiser les données | `Alt + F5` |
| Dupliquer une page | Clic droit sur l'onglet de page → **Dupliquer la page** |
| Aligner les visuels | Sélectionner plusieurs visuels → **Format → Aligner** |

---

## Annexe — Ordre de construction recommandé pour la soutenance

```
Jour 1
  ├── Importer les 7 CSV (POWERBI_IMPORT_GUIDE.md §2)
  ├── Créer la table Calendrier (§1 de ce guide)
  └── Créer les 4 relations (§2)

Jour 2
  ├── Créer toutes les mesures DAX (§3) dans l'ordre Niveau 1 → 4
  ├── Appliquer le thème Station A (§4)
  └── Construire Page 1 — Vue générale (§5)

Jour 3
  ├── Construire Page 2 — Pipeline CRM
  ├── Construire Page 3 — Chatbot & Campagnes
  └── Publier sur Power BI Service (optionnel — POWERBI_SETUP.md §8)
```

---

*Guide généré pour STATIONIA — Station A Corporation*
*Incubateur entrepreneurial marocain · PFE 2024-2026*
