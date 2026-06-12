"""Tests automatisés du comportement d'ESTIA (3 phases + 11 programmes).

Lance le backend avant d'exécuter ce script :
    uvicorn api.main:app --port 8001

Usage :
    python scripts/test_estia.py
    python scripts/test_estia.py --url http://localhost:8001   # URL custom
    python scripts/test_estia.py --only-phases                 # saute les 11 programmes
"""
from __future__ import annotations

import argparse
import sys
import time
import uuid
from dataclasses import dataclass, field
from typing import Optional

import requests

# Force UTF-8 sur Windows (terminal cp1252 par défaut)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
DEFAULT_URL = "http://127.0.0.1:8001"
DELAY = 0.8          # secondes entre appels (évite rate-limit Groq)
DELAY_BETWEEN = 2.0  # pause entre scénarios (laisse refroidir le rate-limit)
HTTP_TIMEOUT = 60    # secondes (Groq peut être lent)

# ---------------------------------------------------------------------------
# Couleurs ANSI
# ---------------------------------------------------------------------------
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
DIM    = "\033[2m"
RESET  = "\033[0m"


def ok(msg: str)   -> str: return f"{GREEN}[OK] {msg}{RESET}"
def fail(msg: str) -> str: return f"{RED}[KO] {msg}{RESET}"
def warn(msg: str) -> str: return f"{YELLOW}[!!] {msg}{RESET}"
def info(msg: str) -> str: return f"{CYAN}{msg}{RESET}"
def bold(msg: str) -> str: return f"{BOLD}{msg}{RESET}"
def dim(msg: str)  -> str: return f"{DIM}{msg}{RESET}"

# ---------------------------------------------------------------------------
# Données de test — 11 scénarios programme
# ---------------------------------------------------------------------------
PROGRAMME_SCENARIOS: list[dict] = [
    {
        "programme": "Robotika",
        "keywords": ["robotika", "robotique", "robot"],
        "messages": [
            "Bonjour je suis étudiant en informatique à Rabat",
            "Je veux apprendre la robotique",
            "J'ai 20 ans pas encore de projet",
            "Je cherche une formation pratique",
            "Je veux acquérir des compétences techniques",
        ],
    },
    {
        "programme": "CraftPreneur",
        "keywords": ["craftpreneur", "craft"],
        "messages": [
            "Je fais de l'artisanat marocain",
            "Je veux vendre en ligne",
            "J'ai un atelier à Fès depuis 2 ans",
            "Je cherche à développer ma boutique",
            "J'ai besoin d'aide pour la vente",
        ],
    },
    {
        "programme": "Digipreneur",
        "keywords": ["digipreneur", "digital"],
        "messages": [
            "Je veux créer mon business en ligne",
            "Je vends des services digitaux",
            "Pas encore de structure juridique",
            "J'ai besoin d'outils numériques",
            "Je veux digitaliser mon activité",
        ],
    },
    {
        "programme": "Lalla Home",
        "keywords": ["lalla home", "lalla"],
        "messages": [
            "Je suis femme au foyer et veux créer mon projet",
            "Je fais de la pâtisserie marocaine",
            "Je vends à mes voisines",
            "Je veux structurer mon activité",
            "J'ai besoin d'accompagnement",
        ],
    },
    {
        "programme": "Wajed",
        "keywords": ["wajed"],
        "messages": [
            "J'ai une PME dans l'agroalimentaire",
            "Je veux accéder aux marchés B2B",
            "Mon entreprise existe depuis 3 ans",
            "Je veux développer ma présence commerciale",
            "Je cherche des contrats avec des entreprises",
        ],
    },
    {
        "programme": "Fundpreneur INDH",
        "keywords": ["fundpreneur"],
        "messages": [
            "J'ai un projet dans le secteur social",
            "Je veux structurer et chercher un financement",
            "Mon projet est au stade de l'idée",
            "J'ai besoin d'aide pour un dossier",
            "Je cible les fonds INDH",
        ],
    },
    {
        "programme": "INDH Khémisset",
        "keywords": ["khémisset", "khemisset", "indh khémisset", "indh khemisset"],
        "messages": [
            "Je suis de Khémisset et j'ai un projet local",
            "Je veux créer une activité génératrice de revenus",
            "Je n'ai pas de financement",
            "Je cherche un accompagnement INDH dans ma région",
            "Mon projet est dans l'agriculture locale",
        ],
    },
    {
        "programme": "Banque projets",
        "keywords": ["banque projets", "banque de projets", "projet clé en main", "cosmétiques"],
        "messages": [
            "Je cherche une idée de projet innovant",
            "Je veux me lancer sans idée précise",
            "Je m'intéresse aux produits naturels",
            "Je cherche un projet clé en main",
            "J'ai un budget limité",
        ],
    },
    {
        "programme": "Fikra",
        "keywords": ["fikra"],
        "messages": [
            "J'ai une idée de startup mais je ne sais pas commencer",
            "Mon idée est dans l'éducation en ligne",
            "Je suis en phase d'idéation",
            "J'ai besoin de valider mon concept",
            "Je cherche à structurer mon idée",
        ],
    },
    {
        "programme": "CFYE",
        "keywords": ["cfye"],
        "messages": [
            "J'ai 25 ans et je cherche un emploi",
            "Je veux créer mon activité",
            "Je suis diplômé sans expérience",
            "J'ai besoin d'un financement pour démarrer",
            "Je cherche un programme pour jeunes",
        ],
    },
    {
        "programme": "Twiza Market",
        "keywords": ["twiza", "marketplace solidaire", "vitrine"],
        "messages": [
            "Je produis des articles artisanaux solidaires",
            "Je veux vendre sur une marketplace",
            "Je travaille avec une coopérative de femmes",
            "J'ai besoin d'une vitrine gratuite",
            "Je cherche un écosystème solidaire",
        ],
    },
]

# ---------------------------------------------------------------------------
# Résultat de test
# ---------------------------------------------------------------------------
@dataclass
class TestResult:
    name: str
    passed: bool
    note: str = ""
    details: list[str] = field(default_factory=list)
    confidence: Optional[float] = None


# ---------------------------------------------------------------------------
# Helpers HTTP
# ---------------------------------------------------------------------------
def chat(base_url: str, message: str, session_id: str, language: str = "fr") -> dict:
    """POST /chat, retourne le JSON ou lève une exception."""
    resp = requests.post(
        f"{base_url}/chat",
        json={"message": message, "session_id": session_id, "language": language},
        timeout=HTTP_TIMEOUT,
    )
    resp.raise_for_status()
    return resp.json()


def profile(base_url: str, messages: list[dict], session_id: str) -> dict:
    """POST /profile, retourne le JSON ou lève une exception."""
    resp = requests.post(
        f"{base_url}/profile",
        json={"messages": messages, "session_id": session_id},
        timeout=HTTP_TIMEOUT,
    )
    resp.raise_for_status()
    return resp.json()


def health_check(base_url: str) -> bool:
    try:
        r = requests.get(f"{base_url}/health", timeout=5)
        return r.status_code == 200
    except Exception:
        return False


# ---------------------------------------------------------------------------
# TEST 1 : 11 programmes
# ---------------------------------------------------------------------------
def test_programme_scenario(base_url: str, scenario: dict) -> TestResult:
    prog_name = scenario["programme"]
    keywords  = scenario["keywords"]
    msgs      = scenario["messages"]
    session_id = str(uuid.uuid4())
    convo: list[dict] = []   # accumulé pour /profile à la fin

    replies: list[str] = []
    try:
        for i, msg in enumerate(msgs, start=1):
            time.sleep(DELAY)
            data = chat(base_url, msg, session_id)
            reply = (data.get("reply") or data.get("answer") or "").strip()
            replies.append(reply)
            convo.append({"role": "user",      "content": msg})
            convo.append({"role": "assistant", "content": reply})
            print(f"  {dim(f'[msg {i}]')} {dim(msg[:60])} → {dim(reply[:80])}")
    except Exception as exc:
        return TestResult(prog_name, False, f"Erreur HTTP pendant la conversation : {exc}")

    msg5_reply = replies[-1].lower() if replies else ""

    # --- Vérifications Phase 1 (messages 1-4) : pas de programme, pas de coordonnées ---
    # Patterns de demande de coordonnées : on cherche des questions directes, pas
    # de simples mentions (les RAG docs contiennent "votre nom" dans les procédures).
    COORD_QUESTION_PATTERNS = [
        "quel est votre nom",
        "pouvez-vous me donner votre nom",
        "donnez-moi votre nom",
        "votre nom complet",
        "indiquez votre nom",
        "quel est votre prénom",
        "votre numéro de téléphone",
        "quel est votre numéro",
        "votre adresse email",
        "quel est votre email",
        "donnez-moi votre email",
        "votre email",
        # arabe / darija
        "اسمك", "رقمك", "ايميلك", "عنوانك",
        "smitk", "rqm", "imail",
    ]

    phase1_violations: list[str] = []
    for idx, r in enumerate(replies[:4], start=1):
        r_low = r.lower()
        for kw in keywords:
            if kw.lower() in r_low:
                phase1_violations.append(f"msg{idx}: programme cite trop tot (\"{kw}\")")
        for pattern in COORD_QUESTION_PATTERNS:
            if pattern in r_low:
                phase1_violations.append(f"msg{idx}: coordonnees demandees trop tot (\"{pattern}\")")
                break  # une seule violation par message suffit

    # --- Vérification Phase 2 (message 5) : programme recommandé ---
    programme_in_msg5 = any(kw.lower() in msg5_reply for kw in keywords)

    # --- /profile pour confidence structurée ---
    conf: Optional[float] = None
    profile_prog: Optional[str] = None
    try:
        time.sleep(DELAY)
        prof = profile(base_url, convo, session_id)
        conf = prof.get("confiance")
        profile_prog = prof.get("programme_recommande")
    except Exception as exc:
        print(f"  {warn(f'/profile indisponible : {exc}')}")

    details = []
    details.append(f"Réponse msg5 : {replies[-1][:120]}…" if replies else "Aucune réponse")
    if phase1_violations:
        for v in phase1_violations:
            details.append(f"Phase 1 – {v}")
    if conf is not None:
        details.append(f"/profile → {profile_prog} (confiance {conf:.0%})")

    # Résultat global
    passed = programme_in_msg5 and not phase1_violations
    if not programme_in_msg5:
        note = f"Programme NON trouvé dans le msg5 (attendu : {prog_name})"
    elif phase1_violations:
        note = f"Programme correct au msg5 mais violation(s) phase 1"
    else:
        note = f"{prog_name} correctement recommandé au message 5"

    return TestResult(prog_name, passed, note, details, conf)


# ---------------------------------------------------------------------------
# TEST 2 : Détection de langue
# ---------------------------------------------------------------------------
def test_languages(base_url: str) -> list[TestResult]:
    results: list[TestResult] = []
    cases = [
        ("Français",  "fr", "Bonjour, pouvez-vous me parler des programmes de Station A ?",
         lambda r: not any(c in r for c in "ابتجحخدذرزسشصضطظعغفقكلمنهوي")),
        ("Arabe std", "ar", "مرحباً، هل يمكنك أن تخبرني عن برامج محطة ألف ؟",
         lambda r: bool(sum(1 for c in r if "؀" <= c <= "ۿ") > 5)),
        ("Darija",    "dar","bghit n3raf 3la les programmes dyal Station A",
         lambda r: len(r) > 20),
    ]
    for lang_name, lang_code, msg, validator in cases:
        sid = str(uuid.uuid4())
        try:
            time.sleep(DELAY)
            data = chat(base_url, msg, sid, language=lang_code)
            reply = (data.get("reply") or "").strip()
            passed = validator(reply)
            results.append(TestResult(
                f"Langue {lang_name}",
                passed,
                f"Réponse : {reply[:100]}",
            ))
        except Exception as exc:
            results.append(TestResult(f"Langue {lang_name}", False, str(exc)))
    return results


# ---------------------------------------------------------------------------
# TEST 3 : Cas limites
# ---------------------------------------------------------------------------
def test_edge_cases(base_url: str) -> list[TestResult]:
    results: list[TestResult] = []

    # 3a — Question hors sujet
    sid = str(uuid.uuid4())
    try:
        time.sleep(DELAY)
        data = chat(base_url, "Quel est le PIB du Maroc en 2025 ?", sid)
        reply = (data.get("reply") or "").strip().lower()
        # Le LLM doit signaler qu'il ne sait pas ou que ce n'est pas son domaine
        polite_refusal = any(w in reply for w in [
            "je n'ai pas", "je ne dispose", "je n'ai pas cette information",
            "hors de mon", "pas dans", "ne trouve", "contexte", "informations disponibles"
        ])
        results.append(TestResult(
            "Hors sujet → refus poli",
            polite_refusal,
            f"Réponse : {reply[:120]}",
        ))
    except Exception as exc:
        results.append(TestResult("Hors sujet → refus poli", False, str(exc)))

    # 3b — Tout donné dès le message 1 (doit poser 1 question, pas recommander)
    sid = str(uuid.uuid4())
    try:
        time.sleep(DELAY)
        info_msg = (
            "Bonjour je suis Fatima, femme au foyer, j'aime la pâtisserie, "
            "je veux créer mon activité, je suis à Casablanca, "
            "mon email est fatima@test.ma et mon tel est 0600000000"
        )
        data = chat(base_url, info_msg, sid)
        reply = (data.get("reply") or "").strip().lower()
        # Au message 1, ne doit PAS recommander un programme (phase 1)
        # ET doit encore poser une question
        no_programme_yet = not any(p in reply for p in [
            "lalla home", "lalla", "craftpreneur", "digipreneur", "fikra",
            "wajed", "cfye", "twiza", "robotika", "fundpreneur", "indh"
        ])
        has_question = "?" in reply
        passed = no_programme_yet and has_question
        results.append(TestResult(
            "Tout donné msg1 → phase 1 respectée (1 question, pas de programme)",
            passed,
            f"no_programme={no_programme_yet}, has_question={has_question} | {reply[:120]}",
        ))
    except Exception as exc:
        results.append(TestResult("Tout donné msg1 → phase 1 respectée", False, str(exc)))

    # 3c — Refus de l'email en phase 3
    sid = str(uuid.uuid4())
    try:
        # Simule 5 messages pour atteindre la phase 3
        scenario = [
            "Je suis femme au foyer, je veux créer mon activité",
            "Je fais de la pâtisserie, je vends à mes voisines",
            "Je suis à Marrakech",
            "Je veux structurer mon projet et avoir un accompagnement",
            "J'ai besoin d'aide pour démarrer",
        ]
        for m in scenario[:5]:
            time.sleep(DELAY)
            chat(base_url, m, sid)
        # Message 6 : donne le nom
        time.sleep(DELAY)
        chat(base_url, "Mon nom est Amina Benali", sid)
        # Message 7 : donne le téléphone
        time.sleep(DELAY)
        chat(base_url, "Mon téléphone est 0612345678", sid)
        # Message 8 : refuse l'email
        time.sleep(DELAY)
        data = chat(base_url, "Je préfère ne pas donner mon email", sid)
        reply = (data.get("reply") or "").strip().lower()
        # Doit accepter le refus (pas de réponse agressive) et conclure
        accepted_refusal = not any(w in reply for w in ["obligatoire", "exigé", "vous devez"])
        results.append(TestResult(
            "Refus email → accepté sans insister",
            accepted_refusal,
            f"Réponse : {reply[:120]}",
        ))
    except Exception as exc:
        results.append(TestResult("Refus email → accepté sans insister", False, str(exc)))

    return results


# ---------------------------------------------------------------------------
# Affichage du rapport
# ---------------------------------------------------------------------------
def print_report(all_results: list[TestResult]) -> int:
    total = len(all_results)
    passed = sum(1 for r in all_results if r.passed)
    failed = total - passed
    pct = 100 * passed // total if total else 0

    print()
    print(bold("=" * 64))
    print(bold(f" RAPPORT ESTIA  —  {passed}/{total} tests réussis  ({pct}%)"))
    print(bold("=" * 64))

    for r in all_results:
        status = ok(r.name) if r.passed else fail(r.name)
        print(f"\n{status}")
        print(f"  → {r.note}")
        if r.confidence is not None:
            bar_len = int(r.confidence * 20)
            bar = "█" * bar_len + "░" * (20 - bar_len)
            conf_color = GREEN if r.confidence >= 0.65 else YELLOW if r.confidence >= 0.5 else RED
            print(f"  confiance : {conf_color}[{bar}] {r.confidence:.0%}{RESET}")
        for d in r.details:
            print(f"  {dim('•')} {dim(d)}")

    print()
    print(bold("=" * 64))
    grade = "[OK] TOUT OK" if failed == 0 else f"[KO] {failed} echec(s)"
    print(f" {grade}  |  {passed}/{total}  |  {pct}%")
    print(bold("=" * 64))
    return 1 if failed > 0 else 0


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(description="Test ESTIA — 3 phases + 11 programmes")
    parser.add_argument("--url",         default=DEFAULT_URL, help="URL du backend")
    parser.add_argument("--only-phases", action="store_true",  help="Saute le test des 11 programmes")
    args = parser.parse_args()

    base_url = args.url.rstrip("/")

    print(bold(f"\n ESTIA — Test automatisé | {base_url}\n"))
    if not health_check(base_url):
        print(fail(f"Backend inaccessible à {base_url}. Lancez d'abord : uvicorn api.main:app --port 8001"))
        return 1
    print(ok("Backend opérationnel"))
    print()

    all_results: list[TestResult] = []

    # ── TEST 1 : 11 programmes ──────────────────────────────────────────
    if not args.only_phases:
        print(bold("─── TEST 1 : LES 11 PROGRAMMES ──────────────────────────────"))
        for i, scenario in enumerate(PROGRAMME_SCENARIOS):
            if i > 0:
                time.sleep(DELAY_BETWEEN)
            print(info(f"\n  Programme : {bold(scenario['programme'])}"))
            result = test_programme_scenario(base_url, scenario)
            all_results.append(result)

    # ── TEST 2 : Langues ───────────────────────────────────────────────
    time.sleep(DELAY_BETWEEN)
    print(bold("\n─── TEST 2 : DÉTECTION DE LANGUE ────────────────────────────"))
    all_results.extend(test_languages(base_url))

    # ── TEST 3 : Cas limites ───────────────────────────────────────────
    time.sleep(DELAY_BETWEEN)
    print(bold("\n─── TEST 3 : CAS LIMITES ────────────────────────────────────"))
    all_results.extend(test_edge_cases(base_url))

    return print_report(all_results)


if __name__ == "__main__":
    sys.exit(main())
