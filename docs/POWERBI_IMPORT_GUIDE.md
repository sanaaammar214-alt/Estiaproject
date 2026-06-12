# Guide d'import Power BI — STATIONIA (Données CSV)

Station A Corporation · Assistant ESTIA · Power BI Desktop

> **Objectif :** Construire le dashboard Power BI complet à partir des 7 CSV
> générés par `scripts/export_sample_csv.py`, sans avoir besoin d'Odoo ou
> de PostgreSQL. Une fois la base Odoo configurée, une seule étape (§8) suffit
> pour basculer en connexion live.

---

## Sommaire
1. [Générer les fichiers CSV](#1-générer-les-fichiers-csv)
2. [Importer les 7 CSV dans Power BI](#2-importer-les-7-csv-dans-power-bi)
3. [Renommer les tables](#3-renommer-les-tables)
4. [Créer la table Calendrier](#4-créer-la-table-calendrier)
5. [Créer les relations (schéma)](#5-créer-les-relations-schéma)
6. [Importer les mesures DAX](#6-importer-les-mesures-dax)
7. [Appliquer le thème Station A](#7-appliquer-le-thème-station-a)
8. [Ordre de construction des 3 pages](#8-ordre-de-construction-des-3-pages)
9. [Basculer vers PostgreSQL live](#9-basculer-vers-postgresql-live)

---

## 1. Générer les fichiers CSV

```powershell
# Depuis la racine du projet
python scripts/export_sample_csv.py
```

Résultat attendu :
```
Generating Power BI sample CSVs…

  ✅ v_leads_summary.csv       — 80 rows
  ✅ v_crm_pipeline.csv        —  5 rows
  ✅ v_leads_by_programme.csv  — 11 rows
  ✅ v_leads_by_source.csv     —  4 rows
  ✅ v_leads_timeline.csv      — 26 rows
  ✅ v_chatbot_sessions.csv    — 50 rows
  ✅ v_campaign_results.csv    — 30 rows

  📁 C:\…\STATIONIA\data\powerbi_sample\
```

---

## 2. Importer les 7 CSV dans Power BI

1. Ouvrir **Power BI Desktop** (version juillet 2024 ou plus récente).
2. **Accueil → Obtenir des données → Texte/CSV**.
3. Naviguer vers `data/powerbi_sample/` et importer les fichiers
   **dans cet ordre** (les agrégats dépendent de `v_leads_summary`) :

| # | Fichier | Lignes |
|---|---------|--------|
| 1 | `v_leads_summary.csv` | 80 |
| 2 | `v_crm_pipeline.csv` | 5 |
| 3 | `v_leads_by_programme.csv` | 11 |
| 4 | `v_leads_by_source.csv` | 4 |
| 5 | `v_leads_timeline.csv` | 26 |
| 6 | `v_chatbot_sessions.csv` | 50 |
| 7 | `v_campaign_results.csv` | 30 |

> **Encodage :** Les CSV sont en **UTF-8 BOM** (utf-8-sig). Power BI le détecte
> automatiquement — aucun réglage manuel nécessaire.

**Vérifications dans Power Query Editor** :
- `create_date`, `session_date`, `send_date`, `week_start` → type **Date** (pas Texte).
- `probability`, `open_rate`, `click_rate`, `conversion_rate` → type **Décimal**.
- `won`, `lost`, `lead_captured` → type **Vrai/Faux** (Booléen).

Pour modifier le type : cliquer sur l'icône de type à gauche du nom de colonne.

---

## 3. Renommer les tables

Dans le **volet Données** (icône tableau à droite), renommer chaque table
importée pour qu'elle corresponde exactement au nom de la vue SQL :

| Nom par défaut (Power BI) | Nom à donner |
|---------------------------|--------------|
| v_leads_summary | `v_leads_summary` |
| v_crm_pipeline | `v_crm_pipeline` |
| v_leads_by_programme | `v_leads_by_programme` |
| v_leads_by_source | `v_leads_by_source` |
| v_leads_timeline | `v_leads_timeline` |
| v_chatbot_sessions | `v_chatbot_sessions` |
| v_campaign_results | `v_campaign_results` |

> Clic droit sur la table dans le volet Données → **Renommer**.

---

## 4. Créer la table Calendrier

Les mesures temporelles (`DATESMTD`, `PREVIOUSMONTH`, filtres de date) exigent
une **table de dates continue** marquée comme telle.

### Étape 4.1 — Créer la table

**Modélisation → Nouvelle table**, puis coller ce DAX exact :

```dax
Calendrier =
ADDCOLUMNS(
    CALENDAR(DATE(2024, 1, 1), DATE(2026, 12, 31)),
    "Année",       YEAR([Date]),
    "Mois",        MONTH([Date]),
    "NomMois",     FORMAT([Date], "MMMM", "fr-FR"),
    "Semaine",     WEEKNUM([Date], 2),
    "Trimestre",   "T" & QUARTER([Date]),
    "YYYY-MM",     FORMAT([Date], "YYYY-MM"),
    "JourSemaine", WEEKDAY([Date], 2)
)
```

### Étape 4.2 — Marquer comme table de dates

1. Sélectionner la table `Calendrier` dans le volet Données.
2. **Outils de table → Marquer comme table de dates**.
3. Colonne de date : `Date`.
4. Cliquer **OK**.

> Sans cette étape, les fonctions time-intelligence (`DATESMTD`, `SAMEPERIODLASTYEAR`)
> ne fonctionneront pas correctement.

---

## 5. Créer les relations (schéma)

Aller dans l'onglet **Modèle** (icône diagramme) et créer les relations
suivantes en faisant glisser les colonnes :

```
┌──────────────────────┐         ┌──────────────────────┐
│   v_leads_summary    │         │     Calendrier        │
│──────────────────────│ N ──→ 1 │──────────────────────│
│ create_date (Date)   │─────────│ Date                 │
└──────────────────────┘         └──────────┬───────────┘
                                             │ 1
                                             │
         ┌───────────────────────────────────┤
         │                                   │
         │ N                                 │ N
┌────────┴─────────────┐         ┌───────────┴──────────┐
│  v_leads_timeline    │         │  v_campaign_results  │
│──────────────────────│         │──────────────────────│
│ week_start (Date)    │         │ send_date (Date)     │
└──────────────────────┘         └──────────────────────┘

┌──────────────────────┐         ┌──────────────────────┐
│   v_leads_summary    │ N ──→ 1 │ v_leads_by_programme │
│──────────────────────│─────────│──────────────────────│
│ programme (Text)     │         │ programme (Text)     │
└──────────────────────┘         └──────────────────────┘

┌──────────────────────┐         ┌──────────────────────┐
│   v_chatbot_sessions │ N ──→ 1 │     Calendrier        │
│──────────────────────│─────────│──────────────────────│
│ session_date (Date)  │         │ Date                 │
└──────────────────────┘         └──────────────────────┘
```

### Paramètres de chaque relation

| Table source | Colonne | Table cible | Colonne | Type | Cardinalité |
|---|---|---|---|---|---|
| v_leads_summary | create_date | Calendrier | Date | Actif | N:1 |
| v_leads_timeline | week_start | Calendrier | Date | Actif | N:1 |
| v_campaign_results | send_date | Calendrier | Date | Actif | N:1 |
| v_chatbot_sessions | session_date | Calendrier | Date | Actif | N:1 |
| v_leads_summary | programme | v_leads_by_programme | programme | Actif | N:1 |

> **Colonne calculée nécessaire** pour `v_leads_timeline` : la colonne
> `week_start` est de type Texte (ISO date). Ajouter une colonne calculée :
> `week_start_date = DATE(LEFT([week_start],4), MID([week_start],6,2), RIGHT([week_start],2))`
> puis créer la relation sur `week_start_date` → `Calendrier[Date]`.

---

## 6. Importer les mesures DAX

Le fichier `docs/powerbi_measures.dax` contient **34 mesures** prêtes à l'emploi.

### Méthode recommandée (copier-coller)

1. Ouvrir `docs/powerbi_measures.dax` dans VS Code ou Notepad.
2. Dans Power BI Desktop, sélectionner la table **`v_leads_summary`** dans
   le volet Données.
3. **Modélisation → Nouvelle mesure**.
4. Copier-coller chaque bloc DAX (tout ce qui suit le `=`).

### Ordre d'import obligatoire

Les mesures s'appellent mutuellement — importer **dans cet ordre** :

```
1.  Total Leads
2.  Leads Gagnés
3.  Taux de Conversion
4.  Objectif Conversion
5.  Leads Ce Mois
6.  Leads Mois Précédent
7.  Δ Leads MoM
8.  Évolution MoM %
9.  Leads Cette Semaine
10. Leads Semaine Précédente
11. Évolution WoW %
12. Top Programme
13. Top Programme Leads
14. Écart vs Objectif
15. Statut Objectif
16. Leads B2G / Leads B2B_B2C / Leads Twiza
17. (Table v_chatbot_sessions) Sessions Totales, Langue Majoritaire, …
18. (Table v_campaign_results) Campagnes Totales, Taux Envoi Campagne, …
```

> Pour changer la table cible d'une mesure : clic droit sur la mesure →
> **Propriétés** → champ **Table d'accueil**.

---

## 7. Appliquer le thème Station A

### Étape 7.1 — Créer le fichier de thème

Créer le fichier `docs/stationa_theme.json` avec ce contenu exact :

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
        "fontFamily": [{ "value": "Segoe UI" }],
        "fontSize":   [{ "value": 11 }]
      }
    },
    "card": {
      "*": {
        "dataLabel": [
          { "fontSize": 28, "fontBold": true }
        ],
        "categoryLabel": [{ "show": true }]
      }
    },
    "tableEx": {
      "*": {
        "header": [
          { "fontColor": { "solid": { "color": "#FFFFFF" } },
            "backColor": { "solid": { "color": "#1B4F72" } } }
        ],
        "values": [
          { "backColor": { "solid": { "color": "#F8F9FA" } } }
        ]
      }
    }
  }
}
```

### Étape 7.2 — Appliquer dans Power BI

1. **Vue → Thèmes → Parcourir les thèmes**.
2. Sélectionner `docs/stationa_theme.json`.
3. Cliquer **Ouvrir** → confirmer l'application.

### Référence couleurs

| Rôle | Hex | Usage |
|---|---|---|
| Primaire | `#1B4F72` | Barres principales, en-têtes, KPI cards 1 & 3 |
| Accent | `#F39C12` | Barres secondaires, KPI cards 2 & 4, accent chart |
| Fond | `#F8F9FA` | Canvas, lignes de tableau alternées |
| Bleu secondaire | `#2E86C1` | 3ᵉ série de données, donut slice Twiza |
| Danger | `#E74C3C` | Lignes de référence, alertes taux conversion |

---

## 8. Ordre de construction des 3 pages

Construire les pages **dans cet ordre** pour que les mesures et les filtres
croisés fonctionnent correctement dès la première page.

### Étape 8.1 — Page 1 : Vue Générale

1. Créer une nouvelle page, la renommer `Vue Générale`.
2. Ajouter les **slicers** en haut (créer les slicers avant les visuels) :
   - Slicer plage de dates → `Calendrier[Date]` → Style : **Entre**
   - Slicer pôle → `v_leads_summary[pole]` → Style : **Liste**
3. Ajouter les **4 KPI Cards** (mesures : `Total Leads`, `Taux de Conversion %`,
   `Leads Ce Mois`, `Top Programme`).
4. Ajouter le **Bar Chart** horizontal : Y=`programme`, X=`Total Leads`.
5. Ajouter le **Donut** : Légende=`pole`, Valeurs=`Total Leads`.
6. Ajouter la **Line Chart** : X=`week_start`, Y=`lead_count`.
7. Ajouter la **Map** : Localisation=`city`, Taille=`Total Leads`.
   *(Activer Bing Maps : Fichier → Options → Sécurité → cocher Bing Maps.)*

### Étape 8.2 — Page 2 : Pipeline CRM

1. Nouvelle page → `Pipeline CRM`.
2. **Funnel Chart** : Catégorie=`stage_name` (triée par `stage_order` ASC),
   Valeurs=`lead_count`. Source : `v_crm_pipeline`.
3. **Gauge** : Valeur=`Taux de Conversion`, Cible=`Objectif Conversion`.
4. **Table** : colonnes partner_name, programme, pole, city, create_date, stage,
   probability. Source : `v_leads_summary`. Tri : `create_date` DESC. Filtre TopN : 10.
5. **Bar Chart** : X=`utm_source`, Y=`taux_conversion_pct`.
   Ajouter une ligne de référence constante à 30 (rouge).
6. **Slicer** : `v_leads_summary[programme]` → Style : **Liste déroulante**.

### Étape 8.3 — Page 3 : Chatbot & Campagnes

1. Nouvelle page → `Chatbot & Campagnes`.
2. **3 KPI Cards** : `Sessions Totales`, `Langue Majoritaire`,
   `Avg Messages par Session`.
3. **Donut** : Légende=`language`, Valeurs=`session_count`.
4. **Line Chart** : X=`session_date`, Y=`session_count`.
5. **Table** des campagnes : campaign_name, programme, send_date, total_sent,
   opened, clicked, converted, channel, open_rate, click_rate, conversion_rate.
   Ajouter une **barre de données** sur `open_rate` (couleur #F39C12).
6. **Slicer** : `v_chatbot_sessions[language]` → Style : **Liste** (fr / ar / darija).

---

## 9. Basculer vers PostgreSQL live

Quand Odoo est configuré et les vues SQL créées (`scripts/powerbi_views.sql`),
remplacer les CSV par une connexion PostgreSQL directe.

### Étape 9.1 — Changer la source de données

1. **Transformer les données → Paramètres de la source de données**.
2. Sélectionner chaque source CSV → **Modifier la source**.
3. Remplacer par :
   - Type : **PostgreSQL**
   - Serveur : `localhost` (ou IP du serveur Docker)
   - Base : `stationa` (valeur de `ODOO_DB` dans `.env`)
   - Utilisateur : `powerbi_reader`
   - Mode : **Importation**
4. Dans le Navigateur, sélectionner la vue correspondante
   (ex. `v_leads_summary` remplace le CSV du même nom).

### Étape 9.2 — Vérifier la compatibilité des colonnes

Les CSV et les vues PostgreSQL ont **exactement les mêmes noms de colonnes**.
Toutes les mesures DAX et les relations restent valides sans modification.

### Étape 9.3 — Refresh planifié (Power BI Service)

1. Publier le rapport : **Fichier → Publier → choisir l'espace de travail**.
2. Installer la **passerelle On-premises** sur la machine hébergeant Docker.
3. Dans Power BI Service → **Paramètres du dataset → Planifier l'actualisation**.
   - Fréquence recommandée : toutes les **4 heures** (opérationnel) ou **1 fois/jour** (direction).
   - Le plan Power BI Pro permet 8 rafraîchissements/jour.

---

*Guide généré pour STATIONIA — Station A Corporation*
