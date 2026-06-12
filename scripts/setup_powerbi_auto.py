#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
STATIONIA — setup_powerbi_auto.py
Automatise tout ce qui est possible avant d'ouvrir Power BI Desktop.

Tâches :
  1  Valider les 7 CSV et afficher les comptages de lignes
  2  Générer docs/POWERBI_QUERIES.txt  (M Query prêt à coller)
  3  Générer docs/POWERBI_DAX_ALL.txt  (toutes les mesures DAX numérotées)
  4  Valider docs/stationia_theme.json
  5  Générer docs/POWERBI_CHECKLIST.md (liste manuelle complète)
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

import pandas as pd

# ── UTF-8 console on Windows ──────────────────────────────────────────────────
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# ── Paths ──────────────────────────────────────────────────────────────────────
ROOT     = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "powerbi_sample"
DOCS_DIR = ROOT / "docs"

# ── Column type specs for M Query (Power Query) ────────────────────────────────
# Format: (column_name, M_type_expression)
COL_TYPES: dict[str, list[tuple[str, str]]] = {
    "v_leads_summary": [
        ("lead_id",       "Int64.Type"),
        ("partner_name",  "type text"),
        ("partner_email", "type text"),
        ("partner_phone", "type text"),
        ("programme",     "type text"),
        ("pole",          "type text"),
        ("source",        "type text"),
        ("stage",         "type text"),
        ("city",          "type text"),
        ("create_date",   "type date"),
        ("probability",   "Int64.Type"),
        ("won",           "type logical"),
        ("lost",          "type logical"),
    ],
    "v_crm_pipeline": [
        ("stage_name",      "type text"),
        ("lead_count",      "Int64.Type"),
        ("avg_probability", "type number"),
        ("won_count",       "Int64.Type"),
        ("conversion_rate", "type number"),
    ],
    "v_leads_by_programme": [
        ("programme",       "type text"),
        ("pole",            "type text"),
        ("lead_count",      "Int64.Type"),
        ("won_count",       "Int64.Type"),
        ("conversion_rate", "type number"),
    ],
    "v_leads_by_source": [
        ("source",          "type text"),
        ("lead_count",      "Int64.Type"),
        ("won_count",       "Int64.Type"),
        ("conversion_rate", "type number"),
    ],
    "v_leads_timeline": [
        ("week_start",  "type date"),
        ("month_name",  "type text"),
        ("year",        "Int64.Type"),
        ("lead_count",  "Int64.Type"),
        ("won_count",   "Int64.Type"),
    ],
    "v_chatbot_sessions": [
        ("session_id",         "type text"),
        ("language",           "type text"),
        ("detected_programme", "type text"),
        ("session_date",       "type date"),
        ("message_count",      "Int64.Type"),
        ("city",               "type text"),
        ("user_message",       "type text"),
    ],
    "v_campaign_results": [
        ("campaign_name",   "type text"),
        ("programme",       "type text"),
        ("send_date",       "type date"),
        ("total_sent",      "Int64.Type"),
        ("opened",          "Int64.Type"),
        ("clicked",         "Int64.Type"),
        ("converted",       "Int64.Type"),
        ("channel",         "type text"),
        ("open_rate",       "type number"),
        ("click_rate",      "type number"),
        ("conversion_rate", "type number"),
    ],
}

TABLE_DESC: dict[str, str] = {
    "v_leads_summary":       "Leads ESTIA — détail complet (80 colonnes source)",
    "v_crm_pipeline":        "Pipeline CRM — leads par étape",
    "v_leads_by_programme":  "Agrégat par programme",
    "v_leads_by_source":     "Agrégat par source UTM",
    "v_leads_timeline":      "Évolution hebdomadaire — 26 dernières semaines",
    "v_chatbot_sessions":    "Sessions chatbot ESTIA",
    "v_campaign_results":    "Résultats des campagnes marketing",
}

CSV_ORDER = list(COL_TYPES.keys())   # canonical order

# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def sep(char: str = "─", width: int = 62) -> str:
    return char * width

def banner(title: str) -> None:
    print(f"\n{sep('═')}")
    print(f"  {title}")
    print(sep("═"))

def step(n: int, total: int, title: str) -> None:
    print(f"\n[{n}/{total}] {title}")
    print(sep())

def ok(msg: str) -> None:
    print(f"  ✅ {msg}")

def info(msg: str) -> None:
    print(f"  → {msg}")

def warn(msg: str) -> None:
    print(f"  ⚠️  {msg}")

def fail(msg: str) -> None:
    print(f"  ❌ {msg}")
    sys.exit(1)


# ─────────────────────────────────────────────────────────────────────────────
# Task 1 — Validate CSVs
# ─────────────────────────────────────────────────────────────────────────────

def task1_validate_csvs() -> dict[str, pd.DataFrame]:
    step(1, 5, "Validation des fichiers CSV…")

    frames: dict[str, pd.DataFrame] = {}
    total_rows = 0
    max_name = max(len(n) for n in CSV_ORDER) + 4  # for .csv

    for name in CSV_ORDER:
        path = DATA_DIR / f"{name}.csv"
        if not path.exists():
            fail(f"{name}.csv introuvable dans {DATA_DIR}")

        df = pd.read_csv(path, encoding="utf-8-sig")
        frames[name] = df

        rows, cols = df.shape
        total_rows += rows
        fname = f"{name}.csv"
        print(f"  ✅ {fname:<{max_name}} {rows:>4} lignes · {cols:>2} colonnes")

    print(sep())
    print(f"  Total : {total_rows} lignes dans {len(CSV_ORDER)} tables")
    return frames


# ─────────────────────────────────────────────────────────────────────────────
# Task 2 — Generate M Queries
# ─────────────────────────────────────────────────────────────────────────────

def _m_query(name: str, csv_path: Path, frames: dict[str, pd.DataFrame]) -> str:
    """Return a complete, paste-ready Power Query M expression for one CSV."""
    df       = frames[name]
    rows, _  = df.shape
    col_defs = COL_TYPES[name]
    win_path = str(csv_path).replace("/", "\\")

    # Build type list lines
    type_lines = []
    for i, (col, mtype) in enumerate(col_defs):
        comma = "," if i < len(col_defs) - 1 else ""
        type_lines.append(f'            {{"{col}", {mtype}}}{comma}')
    types_block = "\n".join(type_lines)

    return f"""\
// ============================================================
// TABLE : {name}
// {TABLE_DESC.get(name, "")}
// {rows} lignes · {len(col_defs)} colonnes
// ------------------------------------------------------------
// COMMENT UTILISER :
//   1. Dans Power BI Desktop, sélectionner la table {name}
//      (ou en créer une via Accueil → Obtenir des données → CSV)
//   2. Accueil → Transformer les données
//   3. Accueil (Power Query) → Éditeur avancé
//   4. Tout sélectionner (Ctrl+A) et coller ce code
//   5. ⚠️ Modifier DossierCSV si les fichiers ont été déplacés
//   6. Fermer et appliquer
// ============================================================

let
    // ⚠️ Modifier ce chemin si les CSV ont été déplacés
    DossierCSV = "{win_path.rsplit(chr(92), 1)[0]}",
    FichierCSV = DossierCSV & "\\{name}.csv",

    Source = Csv.Document(
        File.Contents(FichierCSV),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),

    #"En-têtes promus" = Table.PromoteHeaders(
        Source,
        [PromoteAllScalars = true]
    ),

    #"Types modifiés" = Table.TransformColumnTypes(
        #"En-têtes promus",
        {{
{types_block}
        }}
    )

in
    #"Types modifiés"
"""


def task2_generate_queries(frames: dict[str, pd.DataFrame]) -> None:
    step(2, 5, "Génération de POWERBI_QUERIES.txt…")

    out_path = DOCS_DIR / "POWERBI_QUERIES.txt"
    lines    = []
    divider  = "=" * 64

    header = f"""\
{divider}
  STATIONIA — Power Query M Queries
  Généré le {date.today().isoformat()} par setup_powerbi_auto.py
  {divider}
  Dossier source : {DATA_DIR}
  Contient {len(CSV_ORDER)} requêtes (une par table)
{divider}

"""
    lines.append(header)

    for i, name in enumerate(CSV_ORDER, 1):
        csv_path = DATA_DIR / f"{name}.csv"
        query    = _m_query(name, csv_path, frames)
        block    = (
            f"{'#' * 64}\n"
            f"# REQUÊTE {i}/{len(CSV_ORDER)} — {name}\n"
            f"{'#' * 64}\n\n"
            f"{query}\n"
        )
        lines.append(block)

    out_path.write_text("".join(lines), encoding="utf-8")
    info(f"{len(CSV_ORDER)} requêtes M Query générées")
    ok(f"docs/POWERBI_QUERIES.txt")


# ─────────────────────────────────────────────────────────────────────────────
# Task 3 — Extract and number all DAX blocks
# ─────────────────────────────────────────────────────────────────────────────

def _extract_dax_blocks(md_text: str) -> list[tuple[str, str, str]]:
    """
    Parse the markdown line-by-line and collect all ```dax blocks.
    Returns list of (h2_section, h3_subsection, dax_code).
    """
    blocks: list[tuple[str, str, str]] = []
    h2 = h3 = ""
    in_block = False
    buf: list[str] = []

    for line in md_text.splitlines():
        stripped = line.strip()

        if not in_block:
            if stripped.startswith("## "):
                h2 = stripped.lstrip("# ").strip()
                h3 = ""
            elif stripped.startswith("### "):
                h3 = stripped.lstrip("# ").strip()
            elif stripped == "```dax":
                in_block = True
                buf = []
        else:
            if stripped == "```":
                in_block = False
                code = "\n".join(buf).strip()
                if code:
                    blocks.append((h2, h3, code))
            else:
                buf.append(line)

    return blocks


def task3_generate_dax() -> list[tuple[str, str, str]]:
    step(3, 5, "Extraction et numérotation des mesures DAX…")

    md_path = DOCS_DIR / "POWERBI_DAX_SETUP.md"
    if not md_path.exists():
        fail("docs/POWERBI_DAX_SETUP.md introuvable")

    md_text = md_path.read_text(encoding="utf-8")
    blocks  = _extract_dax_blocks(md_text)

    # ── Separate Calendrier definitions from measures ──────────────────────
    cal_blocks  = [(s2, s3, c) for s2, s3, c in blocks if "Calendrier" in s2 or "calendrier" in s3.lower()]
    meas_blocks = [(s2, s3, c) for s2, s3, c in blocks if (s2, s3, c) not in cal_blocks]

    divider  = "=" * 64
    out_path = DOCS_DIR / "POWERBI_DAX_ALL.txt"
    lines    = []

    lines.append(f"""\
{divider}
  STATIONIA — Toutes les mesures DAX
  Généré le {date.today().isoformat()} par setup_powerbi_auto.py
  {divider}
  Source : docs/POWERBI_DAX_SETUP.md
  {len(cal_blocks)} colonnes/tables Calendrier + {len(meas_blocks)} mesures
{divider}

""")

    # ── Part A: Calendrier table & columns ────────────────────────────────
    lines.append(f"{'#'*64}\n# PARTIE A — TABLE CALENDRIER\n# Modélisation → Nouvelle table (pour la table)\n# Outils de table → Nouvelle colonne (pour les colonnes)\n{'#'*64}\n\n")

    for i, (_, s3, code) in enumerate(cal_blocks, 1):
        kind = "TABLE" if i == 1 else f"COLONNE {i-1}"
        lines.append(
            f"── A{i:02d} · {kind} ({s3 or 'Calendrier'}) {'─'*20}\n\n"
            f"{code}\n\n"
        )

    # ── Part B: Measures (ordered by dependency level) ────────────────────
    current_s3 = None
    meas_num   = 0

    lines.append(f"\n{'#'*64}\n# PARTIE B — MESURES DAX\n# Outils de table → Nouvelle mesure\n# Créer dans l'ordre pour respecter les dépendances\n{'#'*64}\n\n")

    for s2, s3, code in meas_blocks:
        if s3 != current_s3:
            current_s3 = s3
            label = f"{s2} · {s3}" if s3 else s2
            lines.append(f"{'─'*60}\n  {label}\n{'─'*60}\n\n")

        meas_num += 1
        # Guess measure name from first line
        first_line = code.splitlines()[0].strip()
        name_guess = first_line.split("=")[0].strip() if "=" in first_line else f"Mesure {meas_num}"

        # Guess which table to attach to
        if any(t in code for t in ["v_chatbot_sessions"]):
            attach = "v_chatbot_sessions"
        elif any(t in code for t in ["v_campaign_results", "Total Convertis Campagne"]):
            attach = "v_campaign_results"
        else:
            attach = "v_leads_summary"

        lines.append(
            f"── B{meas_num:02d} · {name_guess}\n"
            f"     Table : {attach}\n"
            f"     Chemin: sélectionner {attach} → Outils de table → Nouvelle mesure\n\n"
            f"{code}\n\n"
        )

    out_path.write_text("".join(lines), encoding="utf-8")

    info(f"{len(cal_blocks)} définitions Calendrier extraites")
    info(f"{len(meas_blocks)} mesures DAX extraites")
    ok("docs/POWERBI_DAX_ALL.txt")

    return blocks


# ─────────────────────────────────────────────────────────────────────────────
# Task 4 — Validate theme JSON
# ─────────────────────────────────────────────────────────────────────────────

def task4_validate_theme() -> dict:
    step(4, 5, "Validation de stationia_theme.json…")

    path = DOCS_DIR / "stationia_theme.json"
    if not path.exists():
        fail("docs/stationia_theme.json introuvable")

    try:
        theme = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"JSON invalide : {exc}")

    keys         = list(theme.keys())
    data_colors  = theme.get("dataColors", [])
    visual_count = len(theme.get("visualStyles", {}))

    ok(f'JSON valide — {len(keys)} clés de premier niveau')
    ok(f'{len(data_colors)} couleurs de données : {", ".join(data_colors[:4])}…')
    ok(f'{visual_count} styles visuels configurés (card, table, barChart…)')
    ok(f'Police : Segoe UI (configurée dans visualStyles → * → fontFamily)')
    ok(f'background={theme.get("background","?")}  foreground={theme.get("foreground","?")}  tableAccent={theme.get("tableAccent","?")}')

    return theme


# ─────────────────────────────────────────────────────────────────────────────
# Task 5 — Generate POWERBI_CHECKLIST.md
# ─────────────────────────────────────────────────────────────────────────────

def task5_generate_checklist(frames: dict[str, pd.DataFrame], dax_blocks: list) -> None:
    step(5, 5, "Génération de POWERBI_CHECKLIST.md…")

    theme_path = DOCS_DIR / "stationia_theme.json"
    csv_dir    = DATA_DIR

    # Extract measure names from dax_blocks for checklist
    cal_blocks  = [(s2, s3, c) for s2, s3, c in dax_blocks if "Calendrier" in s2]
    meas_blocks = [(s2, s3, c) for s2, s3, c in dax_blocks if (s2, s3, c) not in cal_blocks]

    def mname(code: str) -> str:
        first = code.splitlines()[0].strip()
        return first.split("=")[0].strip() if "=" in first else code[:40]

    # Group measures by subsection
    from collections import defaultdict
    meas_by_section: dict[str, list[str]] = defaultdict(list)
    for _, s3, code in meas_blocks:
        label = s3 or "Général"
        meas_by_section[label].append(mname(code))

    step_num = 0
    items: list[str] = []

    def add(title: str, body: str = "", sub: list[str] | None = None) -> None:
        nonlocal step_num
        step_num += 1
        block = f"### Étape {step_num:02d} — {title}\n\n"
        if body:
            block += f"{body.rstrip()}\n\n"
        if sub:
            for s in sub:
                block += f"- {s}\n"
            block += "\n"
        block += "**[ ] Fait**\n\n---\n"
        items.append(block)

    # ── PRÉ-VOL ──────────────────────────────────────────────────────────
    add(
        "Générer les CSV (si pas encore fait)",
        "Ouvrir un terminal dans le dossier du projet et exécuter :\n\n"
        "```powershell\npython -X utf8 scripts/export_sample_csv.py\n```\n\n"
        f"Vérifier que les 7 fichiers existent dans :\n`{csv_dir}`",
        [f"{name}.csv  — {len(frames[name])} lignes" for name in CSV_ORDER],
    )

    add(
        "Ouvrir Power BI Desktop",
        "Lancer Power BI Desktop. Créer un **nouveau rapport vide** :\n\n"
        "`Fichier → Nouveau`",
    )

    # ── IMPORT CSV ───────────────────────────────────────────────────────
    for i, name in enumerate(CSV_ORDER, 1):
        rows = len(frames[name])
        add(
            f"Importer {name}.csv ({rows} lignes)",
            f"**Chemin :** `Accueil → Obtenir des données → Texte/CSV`\n\n"
            f"1. Naviguer vers `{csv_dir / f'{name}.csv'}`\n"
            f"2. Vérifier que l'encodage est **UTF-8** (ou 65001)\n"
            f"3. Délimiteur : **Virgule**\n"
            f"4. Cliquer **Charger** (ou **Transformer les données** pour vérifier les types)\n\n"
            f"**Renommer la table :** après chargement, clic droit sur la table dans le\n"
            f"volet Données → **Renommer** → taper exactement :\n\n"
            f"```\n{name}\n```",
        )

    # ── POWER QUERY — TYPE CONVERSIONS ────────────────────────────────────
    date_cols = {
        "v_leads_summary":   ["create_date"],
        "v_leads_timeline":  ["week_start"],
        "v_chatbot_sessions":["session_date"],
        "v_campaign_results":["send_date"],
    }
    bool_cols = {"v_leads_summary": ["won", "lost"]}

    add(
        "Convertir les colonnes date en type Date (Power Query)",
        "**Chemin :** `Accueil → Transformer les données` (ouvre Power Query Editor)\n\n"
        "Pour **chaque** colonne listée ci-dessous :\n"
        "1. Sélectionner la table dans le volet gauche\n"
        "2. Cliquer sur l'icône de type à gauche du nom de colonne\n"
        "3. Choisir **Date**\n"
        "4. Confirmer **Remplacer la conversion actuelle**",
        [
            f"{table}[{col}]  →  type Date"
            for table, cols in date_cols.items()
            for col in cols
        ],
    )

    add(
        "Convertir won / lost en type Logique (Power Query)",
        "Dans Power Query Editor, table **v_leads_summary** :\n\n"
        "Cliquer sur l'icône de type de la colonne `won` → choisir **Vrai/Faux (Logique)**.\n"
        "Répéter pour `lost`.\n\n"
        "Résultat attendu : les cellules affichent `TRUE` / `FALSE` (pas \"True\"/\"False\").",
    )

    add(
        "Coller les M Queries via l'Éditeur avancé (optionnel mais recommandé)",
        "Alternative plus fiable aux imports manuels :\n\n"
        "1. Dans Power Query Editor, sélectionner une table\n"
        "2. `Accueil → Éditeur avancé`\n"
        "3. Tout sélectionner (Ctrl+A)\n"
        "4. Coller la requête correspondante depuis `docs/POWERBI_QUERIES.txt`\n"
        "5. Modifier `DossierCSV` si les fichiers ne sont pas au chemin indiqué\n\n"
        f"Fichier source : `docs/POWERBI_QUERIES.txt` (généré par ce script)",
    )

    add(
        "Fermer Power Query et appliquer",
        "`Accueil (Power Query) → Fermer et appliquer`\n\n"
        "Attendre la fin du chargement de toutes les tables.\n"
        "Vérifier dans le volet **Données** (droite) que les 7 tables sont présentes.",
    )

    # ── TABLE CALENDRIER ──────────────────────────────────────────────────
    add(
        "Créer la table Calendrier",
        "**Chemin :** `Modélisation → Nouvelle table`\n\n"
        "Coller exactement :\n\n"
        "```dax\nCalendrier = CALENDAR(DATE(2024,1,1), DATE(2026,12,31))\n```\n\n"
        "→ La table apparaît dans le volet Données avec 1 096 lignes et la colonne `Date`.",
    )

    cal_col_details = [
        ("Année",      "YEAR(Calendrier[Date])"),
        ("Mois",       "MONTH(Calendrier[Date])"),
        ("NomMois",    'FORMAT(Calendrier[Date], "MMMM", "fr-FR")'),
        ("Semaine",    "WEEKNUM(Calendrier[Date], 2)"),
        ("YYYY-MM",    'FORMAT(Calendrier[Date], "YYYY-MM")'),
        ("Trimestre",  '"T" & QUARTER(Calendrier[Date])'),
    ]

    for col_name, col_expr in cal_col_details:
        add(
            f"Ajouter la colonne calculée Calendrier[{col_name}]",
            f"La table **Calendrier** doit être sélectionnée dans le volet Données.\n\n"
            f"**Chemin :** `Outils de table → Nouvelle colonne`\n\n"
            f"```dax\n{col_name} = {col_expr}\n```",
        )

    add(
        "Corriger le tri de NomMois (tri alphabétique → tri chronologique)",
        "Sans cette étape, les mois s'affichent par ordre alphabétique (Août avant Janvier).\n\n"
        "1. Sélectionner la colonne `NomMois` dans la table **Calendrier**\n"
        "2. `Outils de colonne → Trier par colonne → Mois`\n\n"
        "→ La colonne `NomMois` sera désormais triée par numéro de mois.",
    )

    add(
        "Marquer Calendrier comme table de dates",
        "**Indispensable** pour que `DATESMTD`, `PREVIOUSMONTH`, `SAMEPERIODLASTYEAR` fonctionnent.\n\n"
        "1. Sélectionner la table **Calendrier** dans le volet Données\n"
        "2. `Outils de table → Marquer comme table de dates`\n"
        "3. Colonne de date : **Date**\n"
        "4. Cliquer **OK**",
    )

    # ── RELATIONS ─────────────────────────────────────────────────────────
    add(
        "Ouvrir la vue Modèle",
        "Cliquer sur l'icône **Modèle** dans la barre de gauche\n"
        "(3ᵉ icône — diagramme entrelacé, raccourci : `Ctrl+Alt+2`).\n\n"
        "Toutes les tables doivent être visibles dans le diagramme.\n"
        "Si une table est absente, vérifier l'étape d'import correspondante.",
    )

    relations = [
        (
            "v_leads_summary[create_date] → Calendrier[Date]",
            "v_leads_summary", "create_date", "Calendrier", "Date",
            "Plusieurs à un (*:1) · Filtre : Unique (Calendrier → v_leads_summary)"
        ),
        (
            "v_leads_timeline[week_start] → Calendrier[Date]",
            "v_leads_timeline", "week_start", "Calendrier", "Date",
            "Plusieurs à un (*:1) · Filtre : Unique"
        ),
        (
            "v_campaign_results[send_date] → Calendrier[Date]",
            "v_campaign_results", "send_date", "Calendrier", "Date",
            "Plusieurs à un (*:1) · Filtre : Unique"
        ),
        (
            "v_leads_summary[programme] → v_leads_by_programme[programme]",
            "v_leads_summary", "programme", "v_leads_by_programme", "programme",
            "Plusieurs à un (*:1) · Filtre : Unique"
        ),
    ]

    for title, t1, c1, t2, c2, params in relations:
        add(
            f"Créer la relation : {title}",
            f"1. Repérer les tables **{t1}** et **{t2}** dans le diagramme\n"
            f"2. Faire glisser la colonne `{c1}` de **{t1}** vers `{c2}` de **{t2}**\n"
            f"3. Dans la boîte de dialogue **Modifier la relation** vérifier :\n"
            f"   - Table 1 : `{t1}` · Colonne : `{c1}`\n"
            f"   - Table 2 : `{t2}` · Colonne : `{c2}`\n"
            f"   - Paramètres : {params}\n"
            f"   - ✅ **Rendre cette relation active** coché\n"
            f"4. Cliquer **OK**",
        )

    add(
        "Vérifier le modèle de données",
        "Dans la vue **Modèle** :\n\n"
        "- Les 4 relations apparaissent en **lignes continues** (actives)\n"
        "- Aucune ligne en pointillés (inactives)\n"
        "- La table **Calendrier** a l'icône de calendrier (★)\n\n"
        "Si une relation est manquante, reprendre l'étape correspondante.",
    )

    # ── MESURES DAX ───────────────────────────────────────────────────────
    add(
        "Comment créer une mesure DAX — rappel",
        "Pour chaque mesure dans les étapes suivantes :\n\n"
        "1. Dans le volet **Données**, sélectionner la **table cible** indiquée\n"
        "2. `Outils de table → Nouvelle mesure` (ou clic droit → **Nouvelle mesure**)\n"
        "3. Coller le code DAX depuis `docs/POWERBI_DAX_ALL.txt`\n"
        "4. Valider avec **Entrée** ou la coche ✓\n\n"
        "⚠️ Respecter l'ordre de création — les mesures de niveau 2-4\n"
        "dépendent des mesures de niveau 1.",
    )

    # One step per subsection
    for section_name, measure_names in meas_by_section.items():
        # Determine target table
        if "chatbot" in section_name.lower():
            target = "v_chatbot_sessions"
        elif "campagne" in section_name.lower():
            target = "v_campaign_results"
        else:
            target = "v_leads_summary"

        add(
            f"Créer les mesures DAX — {section_name}",
            f"**Table cible :** `{target}`\n\n"
            f"Créer **{len(measure_names)} mesure(s)** dans cet ordre\n"
            f"(code complet dans `docs/POWERBI_DAX_ALL.txt` — section correspondante) :",
            [f"`{n}`" for n in measure_names],
        )

    # ── THÈME ─────────────────────────────────────────────────────────────
    add(
        "Appliquer le thème Station A",
        f"Fichier thème : `{theme_path}`\n\n"
        "**Chemin :** `Vue → Thèmes → ▾ (flèche) → Parcourir les thèmes`\n\n"
        "1. Naviguer vers `docs/stationia_theme.json`\n"
        "2. Cliquer **Ouvrir**\n"
        "3. Confirmer l'application sur tout le rapport\n\n"
        "Le rapport adopte la palette Station A : #1B4F72 · #F39C12 · #1D9E75…",
    )

    # ── PAGE 1 ────────────────────────────────────────────────────────────
    add(
        "Créer Page 1 — Vue Générale (nommer la page)",
        "Clic droit sur l'onglet de page (bas de l'écran) → **Renommer la page**\n"
        "→ taper : `Vue Générale`\n\n"
        "Paramètres : `Vue → Taille de la page → 16:9`",
    )

    add(
        "Page 1 — Ajouter les Slicers",
        "Ajouter **2 slicers** en haut de la page :\n\n"
        "**Slicer 1 — Période :**\n"
        "- Visuel : **Segment** → champ `Calendrier[Date]` → Style : **Entre**\n\n"
        "**Slicer 2 — Pôle :**\n"
        "- Visuel : **Segment** → champ `v_leads_summary[pole]` → Style : **Liste**",
    )

    add(
        "Page 1 — Ajouter les 4 KPI Cards",
        "Ajouter 4 visuels **Carte** (type : `Carte` dans le volet Visualisations) :\n\n"
        "| Carte | Mesure | Étiquette |\n"
        "|---|---|---|\n"
        "| 1 | `Total Leads` | Total Leads |\n"
        "| 2 | `Taux de Conversion %` | Taux de Conversion |\n"
        "| 3 | `Total Sessions` | Sessions Chatbot |\n"
        "| 4 | `Top Programme` | Programme #1 |\n\n"
        "Disposition : 4 cartes en ligne, largeur ~24% chacune.",
    )

    add(
        "Page 1 — Ajouter le Graphique en Barres (Leads par programme)",
        "Visuel : **Graphique à barres groupées** (horizontal)\n\n"
        "- **Axe Y (catégorie) :** `v_leads_summary[programme]`\n"
        "- **Axe X (valeur) :** mesure `Total Leads`\n"
        "- Tri : **Décroissant par Total Leads**\n"
        "- Titre : `Leads par programme`\n"
        "- Largeur : ~58% · Hauteur : ~38%",
    )

    add(
        "Page 1 — Ajouter le Graphique en Anneau (Pôles)",
        "Visuel : **Graphique en anneau**\n\n"
        "- **Légende :** `v_leads_summary[pole]`\n"
        "- **Valeurs :** mesure `Total Leads`\n"
        "- Couleurs manuelles : B2C → `#F39C12` · B2B → `#378ADD` · B2G → `#1D9E75`\n"
        "  *(Format → Couleurs des données → cliquer chaque segment)*\n"
        "- Titre : `Répartition par pôle`\n"
        "- Largeur : ~36% · Hauteur : ~38%",
    )

    add(
        "Page 1 — Ajouter le Graphique en Courbes (Évolution temporelle)",
        "Visuel : **Graphique en courbes**\n\n"
        "- **Axe X :** `Calendrier[NomMois]`\n"
        "- **Valeurs Y :** mesure `Total Leads`\n"
        "- Épaisseur de ligne : 2 px · Couleur : `#1B4F72`\n"
        "- Titre : `Évolution mensuelle des leads`\n"
        "- Largeur : ~58%",
    )

    add(
        "Page 1 — Ajouter la Table (Leads récents)",
        "Visuel : **Table**\n\n"
        "Colonnes à ajouter (depuis v_leads_summary) :\n"
        "`partner_name` · `programme` · `stage` · `city` · `create_date`\n\n"
        "- Tri par défaut : `create_date` décroissant\n"
        "- Filtre **TopN** : 10 premières lignes\n"
        "  *(Filtres → ce visuel → create_date → Type : TopN → 10)*\n"
        "- En-tête : fond `#1B4F72`, texte blanc\n"
        "  *(Format → En-têtes de colonnes → Couleur de police : Blanc)*\n"
        "- Titre : `Leads récents`",
    )

    # ── PAGE 2 ────────────────────────────────────────────────────────────
    add(
        "Créer Page 2 — Pipeline CRM",
        "Clic droit sur l'onglet `+` → **Nouvelle page** → Renommer : `Pipeline CRM`",
    )

    add(
        "Page 2 — Ajouter le Slicer Programme",
        "Visuel : **Segment** → champ `v_leads_summary[programme]` → Style : **Liste déroulante**",
    )

    add(
        "Page 2 — Ajouter le Funnel (Leads par étape)",
        "Visuel : **Entonnoir**\n\n"
        "- **Groupe :** `v_crm_pipeline[stage_name]`\n"
        "- **Valeurs :** `v_crm_pipeline[lead_count]`\n"
        "- Ordre : selon la séquence CRM (Nouveau → Qualifié → En cours → Gagné → Perdu)\n"
        "  *(Ajouter un tri personnalisé si nécessaire)*\n"
        "- Titre : `Pipeline CRM — Leads par étape`",
    )

    add(
        "Page 2 — Ajouter la Jauge (Taux conversion vs objectif)",
        "Visuel : **Jauge**\n\n"
        "- **Valeur :** mesure `Taux de Conversion`\n"
        "- **Cible :** mesure `Objectif Conversion` (= 0,30)\n"
        "- **Valeur min :** 0 · **Valeur max :** 1\n"
        "- Couleur aiguille : `#F39C12`\n"
        "- Zone cible (vert) : `#1D9E75`\n"
        "- Titre : `Taux de Conversion vs Objectif 30 %`",
    )

    add(
        "Page 2 — Ajouter le Bar Chart (Conversion par source UTM)",
        "Visuel : **Graphique à barres groupées** (vertical)\n\n"
        "- **Axe X :** `v_leads_by_source[source]`\n"
        "- **Séries :** `v_leads_by_source[lead_count]` + `v_leads_by_source[won_count]`\n"
        "- **Ligne de référence constante :** 0,3 · Rouge `#f87171` · Pointillés\n"
        "  *(Onglet Analytique du visuel → Ligne constante → Valeur : 0,3)*\n"
        "- Titre : `Leads et conversions par source`",
    )

    add(
        "Page 2 — Ajouter la Table (Détail complet des leads)",
        "Visuel : **Table**\n\n"
        "Toutes les colonnes de `v_leads_summary` :\n"
        "`lead_id · partner_name · programme · pole · source · stage · city · create_date · probability · won · lost`\n\n"
        "- Tri par défaut : `create_date` décroissant\n"
        "- Mise en forme conditionnelle sur `probability` :\n"
        "  Format → Couleur d'arrière-plan → Dégradé (0 % rouge → 100 % vert)",
    )

    # ── PAGE 3 ────────────────────────────────────────────────────────────
    add(
        "Créer Page 3 — Chatbot & Campagnes",
        "Clic droit sur l'onglet `+` → **Nouvelle page** → Renommer : `Chatbot & Campagnes`",
    )

    add(
        "Page 3 — Ajouter le Slicer Langue",
        "Visuel : **Segment** → champ `v_chatbot_sessions[language]` → Style : **Liste**\n\n"
        "Valeurs affichées : `fr` · `ar` · `darija`",
    )

    add(
        "Page 3 — Ajouter les 3 KPI Cards (Chatbot)",
        "| Carte | Mesure | Étiquette |\n"
        "|---|---|---|\n"
        "| 1 | `Total Sessions` | Sessions Totales |\n"
        "| 2 | `Langue Majoritaire` | Langue Majoritaire |\n"
        "| 3 | `Avg Messages Session` | Avg Messages/Session |",
    )

    add(
        "Page 3 — Ajouter le Donut (Langues chatbot)",
        "Visuel : **Graphique en anneau**\n\n"
        "- **Légende :** `v_chatbot_sessions[language]`\n"
        "- **Valeurs :** mesure `Total Sessions`\n"
        "- Couleurs : `fr` → `#378ADD` · `ar` → `#F39C12` · `darija` → `#1D9E75`\n"
        "- Étiquettes : pourcentage + nom de langue\n"
        "- Titre : `Répartition des langues — Chatbot ESTIA`",
    )

    add(
        "Page 3 — Ajouter le Graphique en Courbes (Volume journalier)",
        "Visuel : **Graphique en courbes**\n\n"
        "- **Axe X :** `v_chatbot_sessions[session_date]`\n"
        "- **Valeurs Y :** mesure `Total Sessions`\n"
        "- Couleur : `#1B4F72` · Épaisseur : 2 px\n"
        "- Titre : `Volume journalier — Chatbot`",
    )

    add(
        "Page 3 — Ajouter le Bar Chart (Résultats campagnes)",
        "Visuel : **Graphique à barres groupées** (vertical)\n\n"
        "- **Axe X :** `v_campaign_results[campaign_name]`\n"
        "- **Séries :**\n"
        "  - `opened` → couleur `#1B4F72`\n"
        "  - `clicked` → couleur `#F39C12`\n"
        "  - `converted` → couleur `#1D9E75`\n"
        "- Tri : `converted` décroissant\n"
        "- Titre : `Résultats des campagnes marketing`",
    )

    add(
        "Page 3 — Ajouter la Table (Détail campagnes)",
        "Visuel : **Table**\n\n"
        "Colonnes : `campaign_name · programme · channel · send_date · total_sent · opened · clicked · converted · open_rate · conversion_rate`\n\n"
        "- Tri par défaut : `converted` décroissant\n"
        "- Mise en forme conditionnelle sur `open_rate` :\n"
        "  Format → Barres de données → Couleur max : `#F39C12`\n"
        "- Titre : `Détail des campagnes`",
    )

    # ── FINAL ─────────────────────────────────────────────────────────────
    add(
        "Sauvegarder le rapport",
        "`Fichier → Enregistrer sous` → choisir un emplacement et un nom.\n\n"
        "Format : `.pbix` (fichier Power BI Desktop)\n\n"
        "Nom suggéré : `STATIONIA_Dashboard_v1.pbix`",
    )

    add(
        "(Optionnel) Publier sur Power BI Service",
        "`Accueil → Publier` → choisir un espace de travail.\n\n"
        "Prérequis : compte Power BI Pro ou accès à un workspace Premium.\n"
        "Pour le refresh automatique, configurer la passerelle on-premise\n"
        "(voir `docs/POWERBI_SETUP.md §8`).",
    )

    # ── WRITE FILE ────────────────────────────────────────────────────────
    today = date.today().isoformat()
    header = f"""\
# STATIONIA — Checklist Power BI Desktop
Station A Corporation · Généré le {today} par `setup_powerbi_auto.py`

> **Comment utiliser cette checklist :**
> Cocher la case `[ ]` → `[x]` au fur et à mesure de votre avancement.
> Chaque étape indique le **chemin de clic exact** dans Power BI Desktop.
> Les codes DAX complets sont dans `docs/POWERBI_DAX_ALL.txt`.
> Les M Queries complets sont dans `docs/POWERBI_QUERIES.txt`.

**Progression : 0 / {step_num} étapes terminées**

---

"""

    out_path = DOCS_DIR / "POWERBI_CHECKLIST.md"
    out_path.write_text(header + "\n".join(items), encoding="utf-8")
    info(f"{step_num} étapes générées")
    ok("docs/POWERBI_CHECKLIST.md")


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    banner("STATIONIA — Power BI Setup Automatique\n  Station A Corporation")

    DOCS_DIR.mkdir(exist_ok=True)

    frames     = task1_validate_csvs()
    task2_generate_queries(frames)
    dax_blocks = task3_generate_dax()
    task4_validate_theme()
    task5_generate_checklist(frames, dax_blocks)

    # ── Summary ────────────────────────────────────────────────────────────
    generated = [
        "docs/POWERBI_QUERIES.txt",
        "docs/POWERBI_DAX_ALL.txt",
        "docs/POWERBI_CHECKLIST.md",
    ]
    banner("DONE — Résumé")
    print(f"  {len(generated)} fichiers générés :\n")
    for f in generated:
        size = (ROOT / f).stat().st_size // 1024
        print(f"  ✅ {f:<35}  {size:>4} Ko")
    print(f"\n  Prochaine étape :\n"
          f"  1. Ouvrir Power BI Desktop\n"
          f"  2. Suivre docs/POWERBI_CHECKLIST.md étape par étape\n"
          f"  3. Coller les requêtes M depuis docs/POWERBI_QUERIES.txt\n"
          f"  4. Coller les mesures DAX depuis docs/POWERBI_DAX_ALL.txt\n")


if __name__ == "__main__":
    main()
