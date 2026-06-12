#!/usr/bin/env python3
"""STATIONIA — Generate Power BI sample CSVs (7 synthetic DataFrames).

Usage:
    python scripts/export_sample_csv.py

Outputs (data/powerbi_sample/):
    v_leads_summary.csv        80 rows
    v_crm_pipeline.csv          5 rows
    v_leads_by_programme.csv   11 rows
    v_leads_by_source.csv       4 rows
    v_leads_timeline.csv       26 rows
    v_chatbot_sessions.csv     50 rows
    v_campaign_results.csv     30 rows
"""
from __future__ import annotations

import random
import unicodedata
import uuid
from datetime import date, timedelta
from pathlib import Path

import sys

import numpy as np
import pandas as pd
from faker import Faker

# Force UTF-8 output on Windows (avoids cp1252 emoji encoding errors)
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# ── Reproducibility ────────────────────────────────────────────────────────────
SEED = 42
fake = Faker("fr_FR")
Faker.seed(SEED)
random.seed(SEED)
np.random.seed(SEED)

# ── Paths ──────────────────────────────────────────────────────────────────────
ROOT    = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "powerbi_sample"
TODAY   = date.today()

# ── Business constants ─────────────────────────────────────────────────────────
PROGRAMMES: list[str] = [
    "Lalla_Home", "Dare", "Robotika", "CFYE", "INDH_Khemisset",
    "Green_Impulse", "CliMark", "Agri_Innov", "Smart_Energie",
    "Lalla_Home_2", "Eco_Artisan",
]
PROG_WEIGHTS: list[int] = [15, 12, 10, 8, 7, 8, 7, 7, 7, 9, 10]

POLE_MAP: dict[str, str] = {
    "Lalla_Home":     "B2C", "Dare":          "B2C", "Lalla_Home_2": "B2C",
    "Robotika":       "B2B", "Green_Impulse": "B2B",
    "CliMark":        "B2B", "Smart_Energie": "B2B",
    "CFYE":           "B2G", "INDH_Khemisset":"B2G",
    "Agri_Innov":     "B2G", "Eco_Artisan":   "B2G",
}

STAGES         = ["Nouveau", "Qualifié", "En cours", "Gagné", "Perdu"]
STAGE_WEIGHTS  = [30, 25, 20, 15, 10]

CITIES         = ["Casablanca", "Rabat", "Marrakech", "Fès", "Agadir", "Tanger", "Meknès", "Oujda"]
CITY_WEIGHTS   = [35, 20, 15, 10, 8, 6, 4, 2]

SOURCES        = ["chatbot", "website", "referral", "event"]
SOURCE_WEIGHTS = [40, 30, 20, 10]

LANGUAGES      = ["fr", "ar", "darija"]
LANG_WEIGHTS   = [52, 31, 17]

FRENCH_MONTHS: dict[int, str] = {
    1: "Janvier",   2: "Février",   3: "Mars",      4: "Avril",
    5: "Mai",       6: "Juin",      7: "Juillet",   8: "Août",
    9: "Septembre", 10: "Octobre",  11: "Novembre", 12: "Décembre",
}

# Moroccan names — Arabic-script and Latin-script mixed ────────────────────────
MOROCCAN_NAMES: list[str] = [
    "فاطمة الزهراء بنعلي", "محمد أمين الإدريسي", "سارة بنسالم",
    "يوسف المرابط", "خديجة الأمراني", "أحمد بوشتة",
    "نجوى العلوي", "إبراهيم الفاسي", "مريم بنكيران", "عمر الحسناوي",
    "Aicha Benali",      "Yassine El Fassi",   "Nadia Ouali",
    "Karim Tazi",        "Fatima Zohra Alami", "Omar Benchekroun",
    "Leila Chraibi",     "Mehdi Lahlou",       "Salma Benhaddou",
    "Amine Kettani",     "Zineb Mansouri",      "Hamid Berrada",
    "Houda Bensouda",    "Rachid Ghazali",      "Siham El Amrani",
    "Tarik Doukkali",    "Malak Benkirane",     "Soufiane Hajji",
    "Imane Chraibi",     "Jawad Alaoui",        "Sanaa Benmoussa",
    "Iliass El Ouadii",  "Hafsa Rifi",          "Younes Belkadi",
    "Rania Tahiri",      "Badr Eddine Filali",  "Ghita Bernouss",
    "Khalid Bennis",     "Meriem Sefiani",      "Adam El Mansouri",
    "Wafaa Kettani",     "Hind Talib",          "Said Alaoui",
    "Rim Boumehdi",      "Nour Eddine Fassi",   "Chaimaa Benali",
    "Saad Bensouda",     "Latifa Znagui",       "Mouad El Idrissi",
    "Ikram Berrada",     "Safae Bennani",       "Hakim Bouzidi",
    "Layla Amrani",      "Marouane Filali",     "Nezha Chouai",
    "Bilal Mansouri",    "Assia Khadiri",       "Nasreddine Bali",
    "Oumaima Berrada",   "Yousra Qachach",
]

CAMPAIGN_NAMES: list[str] = [
    "Lancement Lalla Home — Cohorte 1",
    "Campagne CFYE Printemps 2024",
    "Robotika — Appel à candidatures",
    "Green Impulse — Formulaire d'intérêt",
    "INDH Khémisset — Ouverture inscriptions",
    "Dare — Femmes entrepreneures 2024",
    "Agri Innov — Coopératives agricoles",
    "Smart Energie — Startups cleantech",
    "CliMark — Financement carbone",
    "Eco Artisan — Artisans durables",
    "Lalla Home 2 — Deuxième cohorte",
    "Ramadan 2024 — Tous programmes",
    "Newsletter Été 2024 — Station A",
    "Relance leads inactifs T3-2024",
    "Webinaire Entrepreneuriat Féminin",
    "Forum Station A Casablanca 2024",
    "Campagne SMS Rentrée Septembre",
    "Email Bienvenue Nouveaux inscrits",
    "Relance abandons formulaire CFYE",
    "Push notification app ESTIA",
    "Campagne B2B Green Impulse Q4",
    "Sensibilisation Agri Innov Meknès",
    "Campagne Fin d'Année 2024",
    "Bonne Année 2025 — Station A",
    "Lancement Eco Artisan T1-2025",
    "Robotika — Cohorte 3 ouverte",
    "CFYE — Dernier appel S1-2025",
    "Smart Energie — Partenaires B2B Q2",
    "Dare — Campagne virale S1-2025",
    "Forum Innovation Rabat 2025",
]

FR_MESSAGES: list[str] = [
    "Comment puis-je m'inscrire au programme Lalla Home?",
    "Quelles sont les conditions d'éligibilité pour Dare?",
    "J'ai un projet d'artisanat, quel programme choisir?",
    "Puis-je bénéficier d'une aide financière de Station A?",
    "Quelle est la durée du programme Robotika?",
    "Comment développer mon projet agricole avec Agri Innov?",
    "Je cherche un accompagnement pour ma startup greentech",
    "Quelles villes sont couvertes par INDH Khémisset?",
    "Comment contacter un conseiller Station A?",
    "Y a-t-il un programme pour les jeunes de moins de 30 ans?",
    "Quels documents préparer pour le dossier CFYE?",
    "Quel programme est adapté pour une femme artisane?",
    "Est-ce que Green Impulse accepte les associations?",
    "Comment fonctionne le programme Smart Energie?",
    "Je veux créer une coopérative, par où commencer?",
    "Quel financement pour un projet d'énergie solaire?",
    "Bonjour, je veux en savoir plus sur le programme Dare",
    "Mon projet est dans le secteur textile, que me recommandez-vous?",
]

AR_MESSAGES: list[str] = [
    "كيف يمكنني التسجيل في برنامج لالة الهوم؟",
    "ما هي شروط الاستفادة من برنامج CFYE؟",
    "أبحث عن تمويل لمشروعي الزراعي",
    "هل يمكنني الانضمام إذا كنت من مدينة فاس؟",
    "ما هي مزايا برنامج الطاقة الذكية؟",
    "كيف أقدم مشروعي لبرنامج Green Impulse؟",
    "ما الفرق بين Agri Innov و CliMark؟",
    "هل يشترط وجود شركة مسجلة للتقدم؟",
    "أريد معرفة المزيد عن برنامج Eco Artisan",
    "كيف يتم اختيار المستفيدين من البرنامج؟",
]

DARIJA_MESSAGES: list[str] = [
    "Kifash nsjel f programme Lalla Home?",
    "Chno huma shart dial CFYE?",
    "Bgit nmol projet dial artisanat, chno l programme?",
    "Wash kayn msa3da maliya l machi3at lrajlat?",
    "Fin nkhdm m3a conseil dial station a?",
    "Chhal t9ed l programme Robotika?",
    "Wash Station A kayna f Agadir?",
    "Bgit n3raf wach ana eligible l programme INDH?",
    "Chno khassni dir bash njib financement l projet dial energie?",
    "Wash kayn programme khass b nssa entrepreneurs?",
]


# ── Float column registry ──────────────────────────────────────────────────────
# Columns that must be float64 so to_csv writes "0.1234" (not "0,1234")
# on French-locale Windows and Power BI reads them as numeric automatically.
FLOAT_COLS: dict[str, list[str]] = {
    # v_leads_summary has no float columns — probability stays int64
    "v_crm_pipeline":       ["avg_probability", "conversion_rate"],
    "v_leads_by_programme": ["conversion_rate"],
    "v_leads_by_source":    ["conversion_rate"],
    "v_campaign_results":   ["open_rate", "click_rate", "conversion_rate"],
}


def _cast_floats(name: str, df: pd.DataFrame) -> pd.DataFrame:
    """Cast designated columns to float64 in-place (returns same df)."""
    for col in FLOAT_COLS.get(name, []):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("float64")
    return df


# ── Helpers ────────────────────────────────────────────────────────────────────

def wchoice(choices: list, weights: list):
    return random.choices(choices, weights=weights, k=1)[0]


def rand_date(days_ago_max: int, days_ago_min: int = 0) -> date:
    return TODAY - timedelta(days=random.randint(days_ago_min, days_ago_max))


def moroccan_phone() -> str:
    prefix = random.choice(["06", "07"])
    return f"+212 {prefix[1]}{random.randint(10_000_000, 99_999_999)}"


def _strip_accents(s: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn"
    )


def make_email(name: str, idx: int) -> str:
    if any("؀" <= c <= "ۿ" for c in name):
        domain = random.choice(["gmail.com", "yahoo.fr"])
        return f"candidat{idx:03d}@{domain}"
    slug = _strip_accents(name).lower().replace(" ", ".").replace("'", "")
    domain = random.choice(["gmail.com", "yahoo.fr", "hotmail.com", "outlook.com"])
    return f"{slug}@{domain}"


def prob_for_stage(stage: str) -> int:
    return {
        "Nouveau":  random.randint(5, 20),
        "Qualifié": random.randint(25, 45),
        "En cours": random.randint(50, 70),
        "Gagné":    100,
        "Perdu":    0,
    }[stage]


# ── DataFrame builders ─────────────────────────────────────────────────────────

def make_leads_summary() -> pd.DataFrame:
    # Guarantee ≥1 lead per programme AND per stage
    guaranteed_prog  = PROGRAMMES.copy()
    extra_prog       = random.choices(PROGRAMMES, weights=PROG_WEIGHTS, k=80 - len(PROGRAMMES))
    all_prog         = guaranteed_prog + extra_prog
    random.shuffle(all_prog)

    guaranteed_stage = STAGES.copy()
    extra_stage      = random.choices(STAGES, weights=STAGE_WEIGHTS, k=80 - len(STAGES))
    all_stage        = guaranteed_stage + extra_stage
    random.shuffle(all_stage)

    rows = []
    for i in range(80):
        stage     = all_stage[i]
        programme = all_prog[i]
        name      = random.choice(MOROCCAN_NAMES)
        rows.append({
            "lead_id":       i + 1,
            "partner_name":  name,
            "partner_email": make_email(name, i + 1),
            "partner_phone": moroccan_phone(),
            "programme":     programme,
            "pole":          POLE_MAP[programme],
            "source":        wchoice(SOURCES, SOURCE_WEIGHTS),
            "stage":         stage,
            "city":          wchoice(CITIES, CITY_WEIGHTS),
            "create_date":   rand_date(180).isoformat(),
            "probability":   prob_for_stage(stage),
            "won":           int(stage == "Gagné"),
            "lost":          int(stage == "Perdu"),
        })
    return pd.DataFrame(rows)


def make_crm_pipeline(leads: pd.DataFrame) -> pd.DataFrame:
    order = {s: i for i, s in enumerate(STAGES)}
    agg = (
        leads.groupby("stage")
        .agg(
            lead_count=("lead_id", "count"),
            avg_probability=("probability", "mean"),
            won_count=("won", "sum"),
        )
        .reset_index()
    )
    agg["avg_probability"] = agg["avg_probability"].round(1)
    agg["conversion_rate"] = (agg["won_count"] / agg["lead_count"]).round(4)
    agg["_ord"] = agg["stage"].map(order)
    return (
        agg.sort_values("_ord")
        .drop("_ord", axis=1)
        .rename(columns={"stage": "stage_name"})
        .reset_index(drop=True)
    )


def make_leads_by_programme(leads: pd.DataFrame) -> pd.DataFrame:
    agg = (
        leads.groupby(["programme", "pole"])
        .agg(lead_count=("lead_id", "count"), won_count=("won", "sum"))
        .reset_index()
    )
    agg["conversion_rate"] = (agg["won_count"] / agg["lead_count"]).round(4)
    return agg.sort_values("lead_count", ascending=False).reset_index(drop=True)


def make_leads_by_source(leads: pd.DataFrame) -> pd.DataFrame:
    agg = (
        leads.groupby("source")
        .agg(lead_count=("lead_id", "count"), won_count=("won", "sum"))
        .reset_index()
    )
    agg["conversion_rate"] = (agg["won_count"] / agg["lead_count"]).round(4)
    return agg.sort_values("lead_count", ascending=False).reset_index(drop=True)


def make_leads_timeline(leads: pd.DataFrame) -> pd.DataFrame:
    df = leads.copy()
    df["create_date"] = pd.to_datetime(df["create_date"])
    # Align each date to its Monday (ISO week start)
    df["week_start"] = (
        df["create_date"]
        - pd.to_timedelta(df["create_date"].dt.dayofweek, unit="D")
    ).dt.normalize()

    agg = (
        df.groupby("week_start")
        .agg(lead_count=("lead_id", "count"), won_count=("won", "sum"))
        .reset_index()
    )

    # Scaffold: last 26 Mondays (oldest → newest)
    this_monday = TODAY - timedelta(days=TODAY.weekday())
    mondays = [this_monday - timedelta(weeks=i) for i in range(25, -1, -1)]
    scaffold = pd.DataFrame({"week_start": pd.to_datetime(mondays)})

    merged = scaffold.merge(agg, on="week_start", how="left").fillna(0)
    merged["lead_count"] = merged["lead_count"].astype(int)
    merged["won_count"]  = merged["won_count"].astype(int)

    dt = pd.to_datetime(merged["week_start"])
    merged["month_name"] = dt.dt.month.map(FRENCH_MONTHS) + " " + dt.dt.year.astype(str)
    merged["year"]       = dt.dt.year
    merged["week_start"] = dt.dt.date.astype(str)
    return merged[["week_start", "month_name", "year", "lead_count", "won_count"]]


def make_chatbot_sessions() -> pd.DataFrame:
    lang_msgs = {"fr": FR_MESSAGES, "ar": AR_MESSAGES, "darija": DARIJA_MESSAGES}
    rows = []
    for _ in range(50):
        lang = wchoice(LANGUAGES, LANG_WEIGHTS)
        rows.append({
            "session_id":         str(uuid.uuid4()),
            "language":           lang,
            "detected_programme": wchoice(PROGRAMMES, PROG_WEIGHTS),
            "session_date":       rand_date(90).isoformat(),
            "message_count":      random.randint(3, 12),
            "city":               wchoice(CITIES, CITY_WEIGHTS),
            "user_message":       random.choice(lang_msgs[lang]),
        })
    return pd.DataFrame(rows)


def make_campaign_results() -> pd.DataFrame:
    # Cycle through all 11 programmes across 30 campaigns
    prog_cycle = (PROGRAMMES * 3)[:30]
    rows = []
    for i in range(30):
        programme  = prog_cycle[i]
        total_sent = random.randint(100, 500)
        open_rate  = random.uniform(0.30, 0.60)
        opened     = int(total_sent * open_rate)
        click_rate = random.uniform(0.10, 0.25)
        clicked    = int(opened * click_rate)
        conv_rate  = random.uniform(0.05, 0.15)
        converted  = max(1, int(clicked * conv_rate))
        rows.append({
            "campaign_name":   CAMPAIGN_NAMES[i],
            "programme":       programme,
            "send_date":       rand_date(180, 7).isoformat(),
            "total_sent":      total_sent,
            "opened":          opened,
            "clicked":         clicked,
            "converted":       converted,
            "channel":         wchoice(["whatsapp", "email"], [60, 40]),
            "open_rate":       round(open_rate, 4),
            "click_rate":      round(click_rate, 4),
            "conversion_rate": round(conv_rate, 4),
        })
    return pd.DataFrame(rows)


# ── Main ───────────────────────────────────────────────────────────────────────

def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    leads = make_leads_summary()

    exports: dict[str, pd.DataFrame] = {
        "v_leads_summary":      leads,
        "v_crm_pipeline":       make_crm_pipeline(leads),
        "v_leads_by_programme": make_leads_by_programme(leads),
        "v_leads_by_source":    make_leads_by_source(leads),
        "v_leads_timeline":     make_leads_timeline(leads),
        "v_chatbot_sessions":   make_chatbot_sessions(),
        "v_campaign_results":   make_campaign_results(),
    }

    print("\nGenerating Power BI sample CSVs…\n")
    for name, df in exports.items():
        _cast_floats(name, df)          # ensure float64 before export
        path = OUT_DIR / f"{name}.csv"
        df.to_csv(
            path,
            index=False,
            encoding="utf-8-sig",       # BOM so Excel/Power BI on Windows detects UTF-8
            decimal=".",                 # explicit period — never locale comma
            float_format="%.4f",        # 4 decimal places, consistent precision
        )
        # Spot-check: confirm no comma decimals leaked into numeric columns
        float_cols = FLOAT_COLS.get(name, [])
        if float_cols:
            sample = df[float_cols].iloc[0].to_dict()
            checks = "  ".join(f"{c}={v:.4f}" for c, v in sample.items())
            print(f"  ✅ {name}.csv — {len(df)} rows  [{checks}]")
        else:
            print(f"  ✅ {name}.csv — {len(df)} rows")

    print(f"\n  \U0001f4c1 {OUT_DIR.resolve()}\n")


if __name__ == "__main__":
    main()
