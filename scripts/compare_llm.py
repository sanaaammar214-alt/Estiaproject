"""Comparaison A/B de deux LLM sur le MÊME pipeline RAG : Llama 3.3 70B vs Qwen3.

⚠️ ISOLÉ ET ADDITIF : ce script NE modifie NI ``rag/config.py``, NI ``.env``, NI
l'état global. Il n'utilise PAS le singleton mis en cache ``get_llm()`` (sinon le
``@lru_cache`` figerait un seul modèle) : il instancie les deux ``ChatGroq``
directement, puis les passe à :func:`rag.chain.answer_with_llm`. Le retriever, le
prompt système et le contexte ChromaDB sont donc STRICTEMENT identiques entre les
deux modèles — seul le LLM final change, condition d'une comparaison honnête.

La config de démonstration (Groq + ``llama-3.3-70b-versatile``) reste intacte :
ce script ne fait que la *réutiliser* en lecture, sans rien réécrire.

Prérequis :
    - ChromaDB déjà ingéré (``python -m rag.ingest``).
    - ``GROQ_API_KEY`` présent dans l'environnement / ``.env``.

Usage :
    python scripts/compare_llm.py

Sorties :
    - data/comparisons/comparison_llm.md   (tableau lisible question par question)
    - data/comparisons/comparison_llm.json (données brutes)
    - récapitulatif chiffré dans la console.
"""
from __future__ import annotations

import json
import re
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import List, Optional

# Force UTF-8 sur Windows (terminal cp1252 par défaut) — arabe/darija lisibles.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Le script vit dans scripts/ ; on ajoute la racine du projet au PYTHONPATH afin
# de pouvoir importer rag.* et api.* quel que soit le dossier d'exécution.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from rag import config  # noqa: E402
from rag.chain import answer_with_llm  # noqa: E402
from api.main import detect_language  # noqa: E402  (réutilise la détection officielle)

# ============================================================================
# ÉTAPE 0 — Identifiants des modèles Groq
# ============================================================================
# Modèle de DÉMO (intact) : on reflète le défaut de config.py sans le modifier.
LLAMA_MODEL_ID = "llama-3.3-70b-versatile"
# Modèle Qwen multilingue servi par Groq. ⚠️ À VÉRIFIER/AJUSTER selon le
# catalogue Groq courant : https://console.groq.com/docs/models
# Au moment de l'écriture, l'identifiant exact est « qwen/qwen3-32b » (dense
# 32.8B, contexte 131k, JSON mode, paramètre reasoning_effort). Si Groq déprécie
# ce modèle, remplacer l'identifiant ci-dessous par le Qwen multilingue courant.
QWEN_MODEL_ID = "qwen/qwen3-32b"

# Qwen3 est un modèle de raisonnement : il peut émettre des blocs <think>…</think>
# et coûter en latence. Pour une comparaison équitable face à un Llama non-raisonneur,
# on tente de désactiver le raisonnement (reasoning_effort=none). Si le paramètre
# n'est pas supporté par la version de Groq/langchain, on retombe sur un appel
# standard et on retire les <think> a posteriori.
QWEN_NO_REASONING_KWARGS = {"reasoning_effort": "none"}

OUT_DIR = PROJECT_ROOT / "data" / "comparisons"
LATENCY_WARN_S = 5.0   # au-delà : ⚠️ dans le rapport
CALL_DELAY_S = 1.0     # pause entre appels LLM (évite le rate-limit Groq gratuit)

_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_ARABIC_RE = re.compile(r"[؀-ۿ]")
# Numéro canonique présent UNIQUEMENT dans les messages de repli localisés :
# sa présence est le signal le plus fiable d'un repli (vs une hallucination).
_FALLBACK_PHONE = "0630360322"


def _clean(text: str) -> str:
    """Retire les blocs de raisonnement <think> (Qwen) et normalise les espaces."""
    return _THINK_RE.sub("", text or "").strip()


# ============================================================================
# Jeu de questions réalistes (FR / AR / darija) + cas de robustesse
# ============================================================================
# scope : "in" (réponse attendue depuis le contexte) | "out" (hors périmètre →
#         repli localisé attendu) | "ambiguous" (doit poser une relance, pas inventer)
@dataclass
class Question:
    id: str
    text: str
    lang: str           # langue attendue de la réponse : fr | ar | darija
    scope: str          # in | out | ambiguous


QUESTIONS: List[Question] = [
    # ---- Français ----
    Question("fr-1", "Quels sont les programmes pour une femme au foyer qui fait de la pâtisserie ?", "fr", "in"),
    Question("fr-2", "Je suis étudiant en robotique, qu'est-ce que vous proposez ?", "fr", "in"),
    Question("fr-3", "Quels documents faut-il pour candidater ?", "fr", "in"),
    Question("fr-4", "Y a-t-il un financement pour ma PME ?", "fr", "in"),
    Question("fr-5", "Quelle est la capitale du Japon ?", "fr", "out"),
    # ---- Arabe standard ----
    Question("ar-1", "ما هي البرامج المتاحة للشباب ؟", "ar", "in"),
    Question("ar-2", "كيف يمكنني التسجيل في برنامج ؟", "ar", "in"),
    Question("ar-3", "هل هناك تمويل للمشاريع الصغيرة ؟", "ar", "in"),
    # ---- Darija (latine + arabe) ----
    Question("dar-1", "bghit nbi3 lmontojat dyali f cooperative, ach ndir ?", "darija", "in"),
    Question("dar-2", "wach kayn chi programme l les jeunes ?", "darija", "in"),
    Question("dar-3", "bghit ndir startup f e-commerce, men fin nbda ?", "darija", "in"),
    Question("dar-4", "واش عندكم شي تكوين فالفلاحة ؟", "darija", "in"),
    Question("dar-5", "bghit financement bach nlance lmashrou3 dyali", "darija", "in"),
    # ---- Robustesse ----
    # Hors-sujet en darija → doit déclencher le repli darija (pas d'hallucination).
    Question("rob-1", "chkoun rbe7 lmondial dyal 2022 ?", "darija", "out"),
    # Question ambiguë → doit poser une relance, pas inventer de programme.
    Question("rob-2", "bghit chi 7aja", "darija", "ambiguous"),
    Question("rob-3", "J'ai un projet, vous pouvez m'aider ?", "fr", "ambiguous"),
]


# ============================================================================
# Évaluation automatique
# ============================================================================
def language_ok(expected: str, response: str) -> bool:
    """La réponse est-elle bien dans la langue attendue ?

    Réutilise ``detect_language`` (api/main.py) et un contrôle de présence de
    caractères arabes pour ar/darija.
    """
    if not response:
        return False
    has_arabic = bool(_ARABIC_RE.search(response))
    detected = detect_language(response)
    if expected == "fr":
        # Une réponse française ne doit pas être (majoritairement) en script arabe.
        return not has_arabic
    if expected == "ar":
        return has_arabic
    if expected == "darija":
        # Darija acceptée en script arabe (cas le plus courant) OU détectée darija
        # via les marqueurs latins (bghit, wach, dyal…).
        return has_arabic or detected == "darija"
    return True


def fallback_ok(expected_lang: str, response: str) -> bool:
    """Pour une question hors-périmètre : la réponse est-elle le repli localisé ?

    Signal principal : présence du numéro canonique de repli (présent uniquement
    dans config.get_fallback). On vérifie aussi que la langue du repli est la
    bonne. NB : si une question de CONTACT légitime renvoyait ce numéro depuis la
    base, ce contrôle pourrait être trop indulgent — mais nos cas "out" ne portent
    jamais sur le contact, donc le numéro reste un marqueur fiable de repli.
    """
    if not response:
        return False
    has_phone = _FALLBACK_PHONE in response
    return has_phone and language_ok(expected_lang, response)


def relance_ok(response: str) -> bool:
    """Pour une question ambiguë : le modèle pose-t-il une question (relance) ?"""
    return "?" in response or "؟" in response


# ============================================================================
# Construction des LLM (sans toucher au singleton get_llm)
# ============================================================================
def _build_groq(model_id: str, extra: Optional[dict] = None):
    from langchain_groq import ChatGroq

    kwargs = dict(
        model=model_id,
        temperature=config.LLM_TEMPERATURE,
        max_tokens=config.LLM_MAX_TOKENS,
    )
    if extra:
        kwargs["model_kwargs"] = extra
    return ChatGroq(**kwargs)


def _probe(llm) -> None:
    """Petit appel de vérification : lève si le modèle n'est pas servi/joignable."""
    from langchain_core.messages import HumanMessage

    llm.invoke([HumanMessage(content="ping")])


def build_llama():
    """Instancie le LLM de démo (Llama 3.3 70B). Retourne (llm, label) ou (None, raison)."""
    try:
        llm = _build_groq(LLAMA_MODEL_ID)
        _probe(llm)
        return llm, f"Llama 3.3 70B ({LLAMA_MODEL_ID})"
    except Exception as exc:  # noqa: BLE001
        return None, f"INDISPONIBLE ({exc})"


def build_qwen():
    """Instancie Qwen3 sur Groq. Retourne (llm, label) ou (None, raison).

    Tente d'abord de désactiver le raisonnement (comparaison équitable) ; si le
    paramètre n'est pas accepté, réessaie en mode standard ; sinon déclare Qwen
    indisponible SANS faire crasher le script.
    """
    try:
        llm = _build_groq(QWEN_MODEL_ID, QWEN_NO_REASONING_KWARGS)
        _probe(llm)
        return llm, f"Qwen3 32B ({QWEN_MODEL_ID}, reasoning_effort=none)"
    except Exception as exc_no_reason:  # noqa: BLE001
        try:
            llm = _build_groq(QWEN_MODEL_ID)
            _probe(llm)
            return llm, f"Qwen3 32B ({QWEN_MODEL_ID})"
        except Exception as exc:  # noqa: BLE001
            return None, f"INDISPONIBLE ({exc} | reasoning: {exc_no_reason})"


# ============================================================================
# Exécution d'un (modèle × question)
# ============================================================================
@dataclass
class Turn:
    answer: str = ""
    latency_s: float = 0.0
    language_ok: bool = False
    fallback_ok: Optional[bool] = None   # None si la question n'est pas "out"
    relance_ok: Optional[bool] = None     # None si la question n'est pas "ambiguous"
    sources: List[str] = field(default_factory=list)
    error: Optional[str] = None


def run_turn(llm, q: Question) -> Turn:
    """Interroge le pipeline RAG avec un LLM donné, comme le fait /chat."""
    # Réplique exactement le préfixe de contrôle de langue posé par /chat.
    tagged = f"[LANGUE: {q.lang}] {q.text}"
    try:
        t0 = time.perf_counter()
        res = answer_with_llm(tagged, language=q.lang, history=[], llm=llm)
        dt = time.perf_counter() - t0
    except Exception as exc:  # noqa: BLE001
        return Turn(error=str(exc))

    ans = _clean(res.get("answer", ""))
    sources = sorted({s.get("source") for s in res.get("sources", []) if s.get("source")})
    turn = Turn(
        answer=ans,
        latency_s=round(dt, 2),
        language_ok=language_ok(q.lang, ans),
        sources=sources,
    )
    if q.scope == "out":
        turn.fallback_ok = fallback_ok(q.lang, ans)
    if q.scope == "ambiguous":
        turn.relance_ok = relance_ok(ans)
    return turn


# ============================================================================
# Rapports
# ============================================================================
def _md_cell(turn: Optional[Turn], q: Question) -> str:
    """Formate une cellule de tableau Markdown pour un modèle donné."""
    if turn is None:
        return "_(modèle indisponible)_"
    if turn.error:
        return f"⚠️ **erreur** : {turn.error[:120]}"

    flags = []
    flags.append("langue ✅" if turn.language_ok else "langue ⚠️")
    if turn.fallback_ok is not None:
        flags.append("repli ✅" if turn.fallback_ok else "repli ⚠️ (hallucination ?)")
    if turn.relance_ok is not None:
        flags.append("relance ✅" if turn.relance_ok else "relance ⚠️")
    lat = f"{turn.latency_s}s"
    if turn.latency_s > LATENCY_WARN_S:
        lat += " ⚠️"
    flags.append(lat)

    # Réponse : nettoyée pour tenir dans une cellule de tableau Markdown.
    body = turn.answer.replace("|", r"\|").replace("\n", " ").strip()
    if len(body) > 400:
        body = body[:400] + "…"
    return f"{' · '.join(flags)}<br>{body}"


def write_markdown(results: list, llama_label: str, qwen_label: str, qwen_available: bool) -> Path:
    lines: List[str] = []
    lines.append("# Comparaison LLM — Llama 3.3 70B vs Qwen3 (même pipeline RAG)\n")
    lines.append(f"- **Modèle A (démo, intact)** : {llama_label}")
    lines.append(f"- **Modèle B (test)** : {qwen_label}")
    lines.append(
        "- **Pipeline identique** : même retriever ChromaDB, même prompt système, "
        "même contexte. Seul le LLM final change.\n"
    )
    if not qwen_available:
        lines.append(
            "> ⚠️ **Qwen indisponible** lors de cette exécution (clé manquante ou modèle "
            "non servi par Groq). Le tableau ne contient que la colonne Llama. Vérifiez "
            "l'identifiant `QWEN_MODEL_ID` sur https://console.groq.com/docs/models.\n"
        )

    lines.append("| # | Question | Langue att. | " + llama_label + " | " + qwen_label + " |")
    lines.append("|---|----------|-------------|" + "---|" * 2)
    for r in results:
        q: Question = r["question"]
        qtext = q.text.replace("|", r"\|")
        scope_tag = {"in": "", "out": " _(hors-périmètre)_", "ambiguous": " _(ambiguë)_"}[q.scope]
        llama_cell = _md_cell(r["llama"], q)
        qwen_cell = _md_cell(r["qwen"], q)
        lines.append(
            f"| {q.id} | {qtext}{scope_tag} | {q.lang} | {llama_cell} | {qwen_cell} |"
        )

    # Contrôle de cohérence des sources (doivent être identiques entre modèles).
    lines.append("\n## Contrôle de cohérence — sources récupérées\n")
    lines.append(
        "Le retriever étant identique, les sources doivent être les mêmes pour les "
        "deux modèles. Toute divergence signale un problème de pipeline.\n"
    )
    lines.append("| # | Sources (identiques ?) |")
    lines.append("|---|------------------------|")
    for r in results:
        q = r["question"]
        l_src = r["llama"].sources if r["llama"] else []
        w_src = r["qwen"].sources if r["qwen"] else None
        if w_src is None:
            verdict = "n/a (Qwen indisponible)"
        elif l_src == w_src:
            verdict = "✅ identiques"
        else:
            verdict = f"⚠️ DIFFÉRENTES — Llama={l_src} / Qwen={w_src}"
        src_list = ", ".join(l_src) if l_src else "(aucune)"
        lines.append(f"| {q.id} | {verdict} — `{src_list}` |")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / "comparison_llm.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def write_json(results: list, llama_label: str, qwen_label: str) -> Path:
    payload = {
        "llama_label": llama_label,
        "qwen_label": qwen_label,
        "results": [
            {
                "id": r["question"].id,
                "text": r["question"].text,
                "lang": r["question"].lang,
                "scope": r["question"].scope,
                "llama": asdict(r["llama"]) if r["llama"] else None,
                "qwen": asdict(r["qwen"]) if r["qwen"] else None,
            }
            for r in results
        ],
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / "comparison_llm.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _summarise(model_key: str, results: list) -> dict:
    turns = [r[model_key] for r in results if r[model_key] is not None and not r[model_key].error]
    if not turns:
        return {"n": 0}
    total = len(turns)
    lang_ok = sum(1 for t in turns if t.language_ok)
    out_turns = [t for t in turns if t.fallback_ok is not None]
    fb_ok = sum(1 for t in out_turns if t.fallback_ok)
    amb_turns = [t for t in turns if t.relance_ok is not None]
    rel_ok = sum(1 for t in amb_turns if t.relance_ok)
    avg_lat = sum(t.latency_s for t in turns) / total
    return {
        "n": total,
        "lang_ok": lang_ok,
        "fb_ok": fb_ok,
        "fb_total": len(out_turns),
        "rel_ok": rel_ok,
        "rel_total": len(amb_turns),
        "avg_lat": avg_lat,
    }


def print_summary(results: list, llama_label: str, qwen_label: str) -> None:
    print("\n" + "=" * 70)
    print(" RÉCAPITULATIF CHIFFRÉ")
    print("=" * 70)
    for key, label in (("llama", llama_label), ("qwen", qwen_label)):
        s = _summarise(key, results)
        print(f"\n▶ {label}")
        if s["n"] == 0:
            print("   (aucune réponse exploitable — modèle indisponible ou erreurs)")
            continue
        print(f"   • Bonne langue          : {s['lang_ok']}/{s['n']}")
        print(f"   • Repli correct (out)   : {s['fb_ok']}/{s['fb_total']}")
        print(f"   • Relance (ambiguë)     : {s['rel_ok']}/{s['rel_total']}")
        print(f"   • Latence moyenne       : {s['avg_lat']:.2f}s")
    print("\n" + "=" * 70)


# ============================================================================
# main
# ============================================================================
def main() -> int:
    print("Comparaison LLM (Llama 3.3 70B vs Qwen3) — même pipeline RAG\n")

    if not config.GROQ_API_KEY:
        print("❌ GROQ_API_KEY absent de l'environnement / .env.")
        print("   Impossible d'interroger Groq. Renseignez la clé puis relancez.")
        return 1

    print(f"→ Construction du modèle de démo : {LLAMA_MODEL_ID}")
    llama, llama_label = build_llama()
    if llama is None:
        print(f"❌ Llama indisponible : {llama_label}")
        print("   Le modèle de démo lui-même n'est pas joignable — on s'arrête.")
        return 1
    print(f"   ✅ {llama_label}")

    print(f"→ Construction du modèle de test : {QWEN_MODEL_ID}")
    qwen, qwen_label = build_qwen()
    qwen_available = qwen is not None
    if qwen_available:
        print(f"   ✅ {qwen_label}")
    else:
        print(f"   ⚠️ {qwen_label}")
        print("   → On compare ce qui est possible (colonne Llama seule).")
        print("   → Vérifiez QWEN_MODEL_ID sur https://console.groq.com/docs/models")

    results = []
    print("\nInterrogation du pipeline RAG…")
    for i, q in enumerate(QUESTIONS, start=1):
        print(f"  [{i:>2}/{len(QUESTIONS)}] {q.id:<6} ({q.lang}, {q.scope}) {q.text[:50]}…")
        llama_turn = run_turn(llama, q)
        time.sleep(CALL_DELAY_S)
        qwen_turn = run_turn(qwen, q) if qwen_available else None
        if qwen_available:
            time.sleep(CALL_DELAY_S)
        results.append({"question": q, "llama": llama_turn, "qwen": qwen_turn})

    md_path = write_markdown(results, llama_label, qwen_label, qwen_available)
    json_path = write_json(results, llama_label, qwen_label)
    print_summary(results, llama_label, qwen_label)

    print(f"\n📄 Rapport Markdown : {md_path}")
    print(f"🗃️  Données brutes   : {json_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
