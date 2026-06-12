# STATIONIA — Checklist Power BI Desktop
Station A Corporation · Généré le 2026-06-10 par `setup_powerbi_auto.py`

> **Comment utiliser cette checklist :**
> Cocher la case `[ ]` → `[x]` au fur et à mesure de votre avancement.
> Chaque étape indique le **chemin de clic exact** dans Power BI Desktop.
> Les codes DAX complets sont dans `docs/POWERBI_DAX_ALL.txt`.
> Les M Queries complets sont dans `docs/POWERBI_QUERIES.txt`.

**Progression : 0 / 58 étapes terminées**

---

### Étape 01 — Générer les CSV (si pas encore fait)

Ouvrir un terminal dans le dossier du projet et exécuter :

```powershell
python -X utf8 scripts/export_sample_csv.py
```

Vérifier que les 7 fichiers existent dans :
`C:\Users\HP\Desktop\STATIONIA\data\powerbi_sample`

- v_leads_summary.csv  — 80 lignes
- v_crm_pipeline.csv  — 5 lignes
- v_leads_by_programme.csv  — 11 lignes
- v_leads_by_source.csv  — 4 lignes
- v_leads_timeline.csv  — 26 lignes
- v_chatbot_sessions.csv  — 50 lignes
- v_campaign_results.csv  — 30 lignes

**[ ] Fait**

---

### Étape 02 — Ouvrir Power BI Desktop

Lancer Power BI Desktop. Créer un **nouveau rapport vide** :

`Fichier → Nouveau`

**[ ] Fait**

---

### Étape 03 — Importer v_leads_summary.csv (80 lignes)

**Chemin :** `Accueil → Obtenir des données → Texte/CSV`

1. Naviguer vers `C:\Users\HP\Desktop\STATIONIA\data\powerbi_sample\v_leads_summary.csv`
2. Vérifier que l'encodage est **UTF-8** (ou 65001)
3. Délimiteur : **Virgule**
4. Cliquer **Charger** (ou **Transformer les données** pour vérifier les types)

**Renommer la table :** après chargement, clic droit sur la table dans le
volet Données → **Renommer** → taper exactement :

```
v_leads_summary
```

**[ ] Fait**

---

### Étape 04 — Importer v_crm_pipeline.csv (5 lignes)

**Chemin :** `Accueil → Obtenir des données → Texte/CSV`

1. Naviguer vers `C:\Users\HP\Desktop\STATIONIA\data\powerbi_sample\v_crm_pipeline.csv`
2. Vérifier que l'encodage est **UTF-8** (ou 65001)
3. Délimiteur : **Virgule**
4. Cliquer **Charger** (ou **Transformer les données** pour vérifier les types)

**Renommer la table :** après chargement, clic droit sur la table dans le
volet Données → **Renommer** → taper exactement :

```
v_crm_pipeline
```

**[ ] Fait**

---

### Étape 05 — Importer v_leads_by_programme.csv (11 lignes)

**Chemin :** `Accueil → Obtenir des données → Texte/CSV`

1. Naviguer vers `C:\Users\HP\Desktop\STATIONIA\data\powerbi_sample\v_leads_by_programme.csv`
2. Vérifier que l'encodage est **UTF-8** (ou 65001)
3. Délimiteur : **Virgule**
4. Cliquer **Charger** (ou **Transformer les données** pour vérifier les types)

**Renommer la table :** après chargement, clic droit sur la table dans le
volet Données → **Renommer** → taper exactement :

```
v_leads_by_programme
```

**[ ] Fait**

---

### Étape 06 — Importer v_leads_by_source.csv (4 lignes)

**Chemin :** `Accueil → Obtenir des données → Texte/CSV`

1. Naviguer vers `C:\Users\HP\Desktop\STATIONIA\data\powerbi_sample\v_leads_by_source.csv`
2. Vérifier que l'encodage est **UTF-8** (ou 65001)
3. Délimiteur : **Virgule**
4. Cliquer **Charger** (ou **Transformer les données** pour vérifier les types)

**Renommer la table :** après chargement, clic droit sur la table dans le
volet Données → **Renommer** → taper exactement :

```
v_leads_by_source
```

**[ ] Fait**

---

### Étape 07 — Importer v_leads_timeline.csv (26 lignes)

**Chemin :** `Accueil → Obtenir des données → Texte/CSV`

1. Naviguer vers `C:\Users\HP\Desktop\STATIONIA\data\powerbi_sample\v_leads_timeline.csv`
2. Vérifier que l'encodage est **UTF-8** (ou 65001)
3. Délimiteur : **Virgule**
4. Cliquer **Charger** (ou **Transformer les données** pour vérifier les types)

**Renommer la table :** après chargement, clic droit sur la table dans le
volet Données → **Renommer** → taper exactement :

```
v_leads_timeline
```

**[ ] Fait**

---

### Étape 08 — Importer v_chatbot_sessions.csv (50 lignes)

**Chemin :** `Accueil → Obtenir des données → Texte/CSV`

1. Naviguer vers `C:\Users\HP\Desktop\STATIONIA\data\powerbi_sample\v_chatbot_sessions.csv`
2. Vérifier que l'encodage est **UTF-8** (ou 65001)
3. Délimiteur : **Virgule**
4. Cliquer **Charger** (ou **Transformer les données** pour vérifier les types)

**Renommer la table :** après chargement, clic droit sur la table dans le
volet Données → **Renommer** → taper exactement :

```
v_chatbot_sessions
```

**[ ] Fait**

---

### Étape 09 — Importer v_campaign_results.csv (30 lignes)

**Chemin :** `Accueil → Obtenir des données → Texte/CSV`

1. Naviguer vers `C:\Users\HP\Desktop\STATIONIA\data\powerbi_sample\v_campaign_results.csv`
2. Vérifier que l'encodage est **UTF-8** (ou 65001)
3. Délimiteur : **Virgule**
4. Cliquer **Charger** (ou **Transformer les données** pour vérifier les types)

**Renommer la table :** après chargement, clic droit sur la table dans le
volet Données → **Renommer** → taper exactement :

```
v_campaign_results
```

**[ ] Fait**

---

### Étape 10 — Convertir les colonnes date en type Date (Power Query)

**Chemin :** `Accueil → Transformer les données` (ouvre Power Query Editor)

Pour **chaque** colonne listée ci-dessous :
1. Sélectionner la table dans le volet gauche
2. Cliquer sur l'icône de type à gauche du nom de colonne
3. Choisir **Date**
4. Confirmer **Remplacer la conversion actuelle**

- v_leads_summary[create_date]  →  type Date
- v_leads_timeline[week_start]  →  type Date
- v_chatbot_sessions[session_date]  →  type Date
- v_campaign_results[send_date]  →  type Date

**[ ] Fait**

---

### Étape 11 — Convertir won / lost en type Logique (Power Query)

Dans Power Query Editor, table **v_leads_summary** :

Cliquer sur l'icône de type de la colonne `won` → choisir **Vrai/Faux (Logique)**.
Répéter pour `lost`.

Résultat attendu : les cellules affichent `TRUE` / `FALSE` (pas "True"/"False").

**[ ] Fait**

---

### Étape 12 — Coller les M Queries via l'Éditeur avancé (optionnel mais recommandé)

Alternative plus fiable aux imports manuels :

1. Dans Power Query Editor, sélectionner une table
2. `Accueil → Éditeur avancé`
3. Tout sélectionner (Ctrl+A)
4. Coller la requête correspondante depuis `docs/POWERBI_QUERIES.txt`
5. Modifier `DossierCSV` si les fichiers ne sont pas au chemin indiqué

Fichier source : `docs/POWERBI_QUERIES.txt` (généré par ce script)

**[ ] Fait**

---

### Étape 13 — Fermer Power Query et appliquer

`Accueil (Power Query) → Fermer et appliquer`

Attendre la fin du chargement de toutes les tables.
Vérifier dans le volet **Données** (droite) que les 7 tables sont présentes.

**[ ] Fait**

---

### Étape 14 — Créer la table Calendrier

**Chemin :** `Modélisation → Nouvelle table`

Coller exactement :

```dax
Calendrier = CALENDAR(DATE(2024,1,1), DATE(2026,12,31))
```

→ La table apparaît dans le volet Données avec 1 096 lignes et la colonne `Date`.

**[ ] Fait**

---

### Étape 15 — Ajouter la colonne calculée Calendrier[Année]

La table **Calendrier** doit être sélectionnée dans le volet Données.

**Chemin :** `Outils de table → Nouvelle colonne`

```dax
Année = YEAR(Calendrier[Date])
```

**[ ] Fait**

---

### Étape 16 — Ajouter la colonne calculée Calendrier[Mois]

La table **Calendrier** doit être sélectionnée dans le volet Données.

**Chemin :** `Outils de table → Nouvelle colonne`

```dax
Mois = MONTH(Calendrier[Date])
```

**[ ] Fait**

---

### Étape 17 — Ajouter la colonne calculée Calendrier[NomMois]

La table **Calendrier** doit être sélectionnée dans le volet Données.

**Chemin :** `Outils de table → Nouvelle colonne`

```dax
NomMois = FORMAT(Calendrier[Date], "MMMM", "fr-FR")
```

**[ ] Fait**

---

### Étape 18 — Ajouter la colonne calculée Calendrier[Semaine]

La table **Calendrier** doit être sélectionnée dans le volet Données.

**Chemin :** `Outils de table → Nouvelle colonne`

```dax
Semaine = WEEKNUM(Calendrier[Date], 2)
```

**[ ] Fait**

---

### Étape 19 — Ajouter la colonne calculée Calendrier[YYYY-MM]

La table **Calendrier** doit être sélectionnée dans le volet Données.

**Chemin :** `Outils de table → Nouvelle colonne`

```dax
YYYY-MM = FORMAT(Calendrier[Date], "YYYY-MM")
```

**[ ] Fait**

---

### Étape 20 — Ajouter la colonne calculée Calendrier[Trimestre]

La table **Calendrier** doit être sélectionnée dans le volet Données.

**Chemin :** `Outils de table → Nouvelle colonne`

```dax
Trimestre = "T" & QUARTER(Calendrier[Date])
```

**[ ] Fait**

---

### Étape 21 — Corriger le tri de NomMois (tri alphabétique → tri chronologique)

Sans cette étape, les mois s'affichent par ordre alphabétique (Août avant Janvier).

1. Sélectionner la colonne `NomMois` dans la table **Calendrier**
2. `Outils de colonne → Trier par colonne → Mois`

→ La colonne `NomMois` sera désormais triée par numéro de mois.

**[ ] Fait**

---

### Étape 22 — Marquer Calendrier comme table de dates

**Indispensable** pour que `DATESMTD`, `PREVIOUSMONTH`, `SAMEPERIODLASTYEAR` fonctionnent.

1. Sélectionner la table **Calendrier** dans le volet Données
2. `Outils de table → Marquer comme table de dates`
3. Colonne de date : **Date**
4. Cliquer **OK**

**[ ] Fait**

---

### Étape 23 — Ouvrir la vue Modèle

Cliquer sur l'icône **Modèle** dans la barre de gauche
(3ᵉ icône — diagramme entrelacé, raccourci : `Ctrl+Alt+2`).

Toutes les tables doivent être visibles dans le diagramme.
Si une table est absente, vérifier l'étape d'import correspondante.

**[ ] Fait**

---

### Étape 24 — Créer la relation : v_leads_summary[create_date] → Calendrier[Date]

1. Repérer les tables **v_leads_summary** et **Calendrier** dans le diagramme
2. Faire glisser la colonne `create_date` de **v_leads_summary** vers `Date` de **Calendrier**
3. Dans la boîte de dialogue **Modifier la relation** vérifier :
   - Table 1 : `v_leads_summary` · Colonne : `create_date`
   - Table 2 : `Calendrier` · Colonne : `Date`
   - Paramètres : Plusieurs à un (*:1) · Filtre : Unique (Calendrier → v_leads_summary)
   - ✅ **Rendre cette relation active** coché
4. Cliquer **OK**

**[ ] Fait**

---

### Étape 25 — Créer la relation : v_leads_timeline[week_start] → Calendrier[Date]

1. Repérer les tables **v_leads_timeline** et **Calendrier** dans le diagramme
2. Faire glisser la colonne `week_start` de **v_leads_timeline** vers `Date` de **Calendrier**
3. Dans la boîte de dialogue **Modifier la relation** vérifier :
   - Table 1 : `v_leads_timeline` · Colonne : `week_start`
   - Table 2 : `Calendrier` · Colonne : `Date`
   - Paramètres : Plusieurs à un (*:1) · Filtre : Unique
   - ✅ **Rendre cette relation active** coché
4. Cliquer **OK**

**[ ] Fait**

---

### Étape 26 — Créer la relation : v_campaign_results[send_date] → Calendrier[Date]

1. Repérer les tables **v_campaign_results** et **Calendrier** dans le diagramme
2. Faire glisser la colonne `send_date` de **v_campaign_results** vers `Date` de **Calendrier**
3. Dans la boîte de dialogue **Modifier la relation** vérifier :
   - Table 1 : `v_campaign_results` · Colonne : `send_date`
   - Table 2 : `Calendrier` · Colonne : `Date`
   - Paramètres : Plusieurs à un (*:1) · Filtre : Unique
   - ✅ **Rendre cette relation active** coché
4. Cliquer **OK**

**[ ] Fait**

---

### Étape 27 — Créer la relation : v_leads_summary[programme] → v_leads_by_programme[programme]

1. Repérer les tables **v_leads_summary** et **v_leads_by_programme** dans le diagramme
2. Faire glisser la colonne `programme` de **v_leads_summary** vers `programme` de **v_leads_by_programme**
3. Dans la boîte de dialogue **Modifier la relation** vérifier :
   - Table 1 : `v_leads_summary` · Colonne : `programme`
   - Table 2 : `v_leads_by_programme` · Colonne : `programme`
   - Paramètres : Plusieurs à un (*:1) · Filtre : Unique
   - ✅ **Rendre cette relation active** coché
4. Cliquer **OK**

**[ ] Fait**

---

### Étape 28 — Vérifier le modèle de données

Dans la vue **Modèle** :

- Les 4 relations apparaissent en **lignes continues** (actives)
- Aucune ligne en pointillés (inactives)
- La table **Calendrier** a l'icône de calendrier (★)

Si une relation est manquante, reprendre l'étape correspondante.

**[ ] Fait**

---

### Étape 29 — Comment créer une mesure DAX — rappel

Pour chaque mesure dans les étapes suivantes :

1. Dans le volet **Données**, sélectionner la **table cible** indiquée
2. `Outils de table → Nouvelle mesure` (ou clic droit → **Nouvelle mesure**)
3. Coller le code DAX depuis `docs/POWERBI_DAX_ALL.txt`
4. Valider avec **Entrée** ou la coche ✓

⚠️ Respecter l'ordre de création — les mesures de niveau 2-4
dépendent des mesures de niveau 1.

**[ ] Fait**

---

### Étape 30 — Créer les mesures DAX — 3.1 KPIs de base

**Table cible :** `v_leads_summary`

Créer **9 mesure(s)** dans cet ordre
(code complet dans `docs/POWERBI_DAX_ALL.txt` — section correspondante) :

- `Total Leads`
- `Leads Gagnés`
- `Leads Perdus`
- `Leads En Cours`
- `Taux de Conversion`
- `Taux de Conversion %`
- `Objectif Conversion`
- `Écart vs Objectif`
- `Statut Objectif`

**[ ] Fait**

---

### Étape 31 — Créer les mesures DAX — 3.2 Mesures temporelles

**Table cible :** `v_leads_summary`

Créer **10 mesure(s)** dans cet ordre
(code complet dans `docs/POWERBI_DAX_ALL.txt` — section correspondante) :

- `Leads Ce Mois`
- `Leads Mois Précédent`
- `Δ Leads MoM`
- `Évolution MoM %`
- `Leads Cette Semaine`
- `Leads Semaine Précédente`
- `Évolution WoW %`
- `Leads Cumul Année`
- `Leads Même Période An Dernier`
- `Évolution YoY %`

**[ ] Fait**

---

### Étape 32 — Créer les mesures DAX — 3.3 Mesures par segment

**Table cible :** `v_leads_summary`

Créer **11 mesure(s)** dans cet ordre
(code complet dans `docs/POWERBI_DAX_ALL.txt` — section correspondante) :

- `Top Programme`
- `Top Programme Leads`
- `Leads B2C`
- `Leads B2B`
- `Leads B2G`
- `Part B2C %`
- `Part B2B %`
- `Part B2G %`
- `Taux Conversion B2C`
- `Taux Conversion B2B`
- `Taux Conversion B2G`

**[ ] Fait**

---

### Étape 33 — Créer les mesures DAX — 3.4 Mesures chatbot

**Table cible :** `v_chatbot_sessions`

Créer **9 mesure(s)** dans cet ordre
(code complet dans `docs/POWERBI_DAX_ALL.txt` — section correspondante) :

- `Total Sessions`
- `Sessions Français`
- `Sessions Arabe`
- `Sessions Darija`
- `Part Français %`
- `Part Arabe %`
- `Part Darija %`
- `Avg Messages Session`
- `Langue Majoritaire`

**[ ] Fait**

---

### Étape 34 — Créer les mesures DAX — 3.5 Mesures campagnes

**Table cible :** `v_campaign_results`

Créer **9 mesure(s)** dans cet ordre
(code complet dans `docs/POWERBI_DAX_ALL.txt` — section correspondante) :

- `Total Envois`
- `Total Ouverts`
- `Total Clics`
- `Total Convertis Campagne`
- `Taux Ouverture Moyen`
- `Taux Clic Moyen`
- `Taux Conversion Campagne`
- `Campagnes Totales`
- `Meilleure Campagne`

**[ ] Fait**

---

### Étape 35 — Créer les mesures DAX — 3.6 Formatage et affichage

**Table cible :** `v_leads_summary`

Créer **3 mesure(s)** dans cet ordre
(code complet dans `docs/POWERBI_DAX_ALL.txt` — section correspondante) :

- `Valeur KPI Leads`
- `Tendance MoM Label`
- `Statut Conversion Couleur`

**[ ] Fait**

---

### Étape 36 — Appliquer le thème Station A

Fichier thème : `C:\Users\HP\Desktop\STATIONIA\docs\stationia_theme.json`

**Chemin :** `Vue → Thèmes → ▾ (flèche) → Parcourir les thèmes`

1. Naviguer vers `docs/stationia_theme.json`
2. Cliquer **Ouvrir**
3. Confirmer l'application sur tout le rapport

Le rapport adopte la palette Station A : #1B4F72 · #F39C12 · #1D9E75…

**[ ] Fait**

---

### Étape 37 — Créer Page 1 — Vue Générale (nommer la page)

Clic droit sur l'onglet de page (bas de l'écran) → **Renommer la page**
→ taper : `Vue Générale`

Paramètres : `Vue → Taille de la page → 16:9`

**[ ] Fait**

---

### Étape 38 — Page 1 — Ajouter les Slicers

Ajouter **2 slicers** en haut de la page :

**Slicer 1 — Période :**
- Visuel : **Segment** → champ `Calendrier[Date]` → Style : **Entre**

**Slicer 2 — Pôle :**
- Visuel : **Segment** → champ `v_leads_summary[pole]` → Style : **Liste**

**[ ] Fait**

---

### Étape 39 — Page 1 — Ajouter les 4 KPI Cards

Ajouter 4 visuels **Carte** (type : `Carte` dans le volet Visualisations) :

| Carte | Mesure | Étiquette |
|---|---|---|
| 1 | `Total Leads` | Total Leads |
| 2 | `Taux de Conversion %` | Taux de Conversion |
| 3 | `Total Sessions` | Sessions Chatbot |
| 4 | `Top Programme` | Programme #1 |

Disposition : 4 cartes en ligne, largeur ~24% chacune.

**[ ] Fait**

---

### Étape 40 — Page 1 — Ajouter le Graphique en Barres (Leads par programme)

Visuel : **Graphique à barres groupées** (horizontal)

- **Axe Y (catégorie) :** `v_leads_summary[programme]`
- **Axe X (valeur) :** mesure `Total Leads`
- Tri : **Décroissant par Total Leads**
- Titre : `Leads par programme`
- Largeur : ~58% · Hauteur : ~38%

**[ ] Fait**

---

### Étape 41 — Page 1 — Ajouter le Graphique en Anneau (Pôles)

Visuel : **Graphique en anneau**

- **Légende :** `v_leads_summary[pole]`
- **Valeurs :** mesure `Total Leads`
- Couleurs manuelles : B2C → `#F39C12` · B2B → `#378ADD` · B2G → `#1D9E75`
  *(Format → Couleurs des données → cliquer chaque segment)*
- Titre : `Répartition par pôle`
- Largeur : ~36% · Hauteur : ~38%

**[ ] Fait**

---

### Étape 42 — Page 1 — Ajouter le Graphique en Courbes (Évolution temporelle)

Visuel : **Graphique en courbes**

- **Axe X :** `Calendrier[NomMois]`
- **Valeurs Y :** mesure `Total Leads`
- Épaisseur de ligne : 2 px · Couleur : `#1B4F72`
- Titre : `Évolution mensuelle des leads`
- Largeur : ~58%

**[ ] Fait**

---

### Étape 43 — Page 1 — Ajouter la Table (Leads récents)

Visuel : **Table**

Colonnes à ajouter (depuis v_leads_summary) :
`partner_name` · `programme` · `stage` · `city` · `create_date`

- Tri par défaut : `create_date` décroissant
- Filtre **TopN** : 10 premières lignes
  *(Filtres → ce visuel → create_date → Type : TopN → 10)*
- En-tête : fond `#1B4F72`, texte blanc
  *(Format → En-têtes de colonnes → Couleur de police : Blanc)*
- Titre : `Leads récents`

**[ ] Fait**

---

### Étape 44 — Créer Page 2 — Pipeline CRM

Clic droit sur l'onglet `+` → **Nouvelle page** → Renommer : `Pipeline CRM`

**[ ] Fait**

---

### Étape 45 — Page 2 — Ajouter le Slicer Programme

Visuel : **Segment** → champ `v_leads_summary[programme]` → Style : **Liste déroulante**

**[ ] Fait**

---

### Étape 46 — Page 2 — Ajouter le Funnel (Leads par étape)

Visuel : **Entonnoir**

- **Groupe :** `v_crm_pipeline[stage_name]`
- **Valeurs :** `v_crm_pipeline[lead_count]`
- Ordre : selon la séquence CRM (Nouveau → Qualifié → En cours → Gagné → Perdu)
  *(Ajouter un tri personnalisé si nécessaire)*
- Titre : `Pipeline CRM — Leads par étape`

**[ ] Fait**

---

### Étape 47 — Page 2 — Ajouter la Jauge (Taux conversion vs objectif)

Visuel : **Jauge**

- **Valeur :** mesure `Taux de Conversion`
- **Cible :** mesure `Objectif Conversion` (= 0,30)
- **Valeur min :** 0 · **Valeur max :** 1
- Couleur aiguille : `#F39C12`
- Zone cible (vert) : `#1D9E75`
- Titre : `Taux de Conversion vs Objectif 30 %`

**[ ] Fait**

---

### Étape 48 — Page 2 — Ajouter le Bar Chart (Conversion par source UTM)

Visuel : **Graphique à barres groupées** (vertical)

- **Axe X :** `v_leads_by_source[source]`
- **Séries :** `v_leads_by_source[lead_count]` + `v_leads_by_source[won_count]`
- **Ligne de référence constante :** 0,3 · Rouge `#f87171` · Pointillés
  *(Onglet Analytique du visuel → Ligne constante → Valeur : 0,3)*
- Titre : `Leads et conversions par source`

**[ ] Fait**

---

### Étape 49 — Page 2 — Ajouter la Table (Détail complet des leads)

Visuel : **Table**

Toutes les colonnes de `v_leads_summary` :
`lead_id · partner_name · programme · pole · source · stage · city · create_date · probability · won · lost`

- Tri par défaut : `create_date` décroissant
- Mise en forme conditionnelle sur `probability` :
  Format → Couleur d'arrière-plan → Dégradé (0 % rouge → 100 % vert)

**[ ] Fait**

---

### Étape 50 — Créer Page 3 — Chatbot & Campagnes

Clic droit sur l'onglet `+` → **Nouvelle page** → Renommer : `Chatbot & Campagnes`

**[ ] Fait**

---

### Étape 51 — Page 3 — Ajouter le Slicer Langue

Visuel : **Segment** → champ `v_chatbot_sessions[language]` → Style : **Liste**

Valeurs affichées : `fr` · `ar` · `darija`

**[ ] Fait**

---

### Étape 52 — Page 3 — Ajouter les 3 KPI Cards (Chatbot)

| Carte | Mesure | Étiquette |
|---|---|---|
| 1 | `Total Sessions` | Sessions Totales |
| 2 | `Langue Majoritaire` | Langue Majoritaire |
| 3 | `Avg Messages Session` | Avg Messages/Session |

**[ ] Fait**

---

### Étape 53 — Page 3 — Ajouter le Donut (Langues chatbot)

Visuel : **Graphique en anneau**

- **Légende :** `v_chatbot_sessions[language]`
- **Valeurs :** mesure `Total Sessions`
- Couleurs : `fr` → `#378ADD` · `ar` → `#F39C12` · `darija` → `#1D9E75`
- Étiquettes : pourcentage + nom de langue
- Titre : `Répartition des langues — Chatbot ESTIA`

**[ ] Fait**

---

### Étape 54 — Page 3 — Ajouter le Graphique en Courbes (Volume journalier)

Visuel : **Graphique en courbes**

- **Axe X :** `v_chatbot_sessions[session_date]`
- **Valeurs Y :** mesure `Total Sessions`
- Couleur : `#1B4F72` · Épaisseur : 2 px
- Titre : `Volume journalier — Chatbot`

**[ ] Fait**

---

### Étape 55 — Page 3 — Ajouter le Bar Chart (Résultats campagnes)

Visuel : **Graphique à barres groupées** (vertical)

- **Axe X :** `v_campaign_results[campaign_name]`
- **Séries :**
  - `opened` → couleur `#1B4F72`
  - `clicked` → couleur `#F39C12`
  - `converted` → couleur `#1D9E75`
- Tri : `converted` décroissant
- Titre : `Résultats des campagnes marketing`

**[ ] Fait**

---

### Étape 56 — Page 3 — Ajouter la Table (Détail campagnes)

Visuel : **Table**

Colonnes : `campaign_name · programme · channel · send_date · total_sent · opened · clicked · converted · open_rate · conversion_rate`

- Tri par défaut : `converted` décroissant
- Mise en forme conditionnelle sur `open_rate` :
  Format → Barres de données → Couleur max : `#F39C12`
- Titre : `Détail des campagnes`

**[ ] Fait**

---

### Étape 57 — Sauvegarder le rapport

`Fichier → Enregistrer sous` → choisir un emplacement et un nom.

Format : `.pbix` (fichier Power BI Desktop)

Nom suggéré : `STATIONIA_Dashboard_v1.pbix`

**[ ] Fait**

---

### Étape 58 — (Optionnel) Publier sur Power BI Service

`Accueil → Publier` → choisir un espace de travail.

Prérequis : compte Power BI Pro ou accès à un workspace Premium.
Pour le refresh automatique, configurer la passerelle on-premise
(voir `docs/POWERBI_SETUP.md §8`).

**[ ] Fait**

---
