"""Deterministic programme recommendation rules for ESTIA.

The LLM is good at wording, but programme selection must be stable for the
demo scenarios. This module encodes the priority rules used by both /chat and
/profile so the two surfaces do not disagree.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Optional


PROGRAMME_LABELS = {
    "Lalla_Home": "Lalla Home",
    "CraftPreneur": "CraftPreneur",
    "BoostJob": "BoostJob",
    "Robotika": "Robotika",
    "Digipreneur": "Digipreneur",
    "INDH": "INDH",
    "INDH_Khemisset": "INDH Khemisset",
    "Fundpreneur_INDH": "Fundpreneur INDH",
    "Fikra": "Fikra",
    "Tamwil": "Tamwil",
    "Wajed": "Wajed",
    "CFYE": "CFYE",
    "Twiza_Market": "Twiza Market",
    "Banque_projets": "Banque projets",
}

PROGRAMME_REASONS = {
    "Lalla_Home": "Profil femme/foyer avec activite cuisine, patisserie ou couture a domicile.",
    "CraftPreneur": "Activite artisanale avec atelier ou produits physiques a vendre en ligne.",
    "BoostJob": "Besoin centre sur l'insertion professionnelle et la recherche d'emploi salarie.",
    "Robotika": "Profil etudiant ou technique interesse par la robotique et la programmation.",
    "Digipreneur": "Activite purement digitale, services en ligne ou reseaux sociaux, sans produit physique.",
    "INDH": "Projet local rattache a l'accompagnement INDH.",
    "INDH_Khemisset": "Projet local mentionnant Khemisset, prioritaire pour le programme INDH Khemisset.",
    "Fundpreneur_INDH": "Projet social ou communautaire avec besoin de dossier/financement INDH.",
    "Fikra": "Idee existante a structurer, valider ou transformer en concept.",
    "Tamwil": "Projet deja structure avec besoin de financement ou d'investissement.",
    "Wajed": "PME existante visant les marches B2B/B2G, contrats et croissance commerciale.",
    "CFYE": "Jeune porteur diplome ou sans experience cherchant a demarrer son activite.",
    "Twiza_Market": "Cooperative, collectif solidaire ou besoin de vitrine marketplace gratuite.",
    "Banque_projets": "Porteur sans idee precise cherchant un projet cle en main.",
}


def programme_label(token: Optional[str]) -> str:
    """Return a readable programme label."""
    if not token:
        return "Station A"
    return PROGRAMME_LABELS.get(token, token.replace("_", " "))


def recommendation_reason(token: Optional[str]) -> str:
    """Return the short business reason associated with a programme token."""
    if not token:
        return ""
    return PROGRAMME_REASONS.get(token, "")


def _fold(text: str) -> str:
    """Lowercase + accent-insensitive + punctuation-normalized text."""
    text = text or ""
    decomposed = unicodedata.normalize("NFD", text.lower())
    no_accents = "".join(c for c in decomposed if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", no_accents.replace("'", " ")).strip()


def _has_any(text: str, needles: tuple[str, ...]) -> bool:
    return any(needle in text for needle in needles)


def _age_18_35(text: str) -> bool:
    for match in re.finditer(r"\b([1-9][0-9])\s*(?:ans|an)\b", text):
        age = int(match.group(1))
        if 18 <= age <= 35:
            return True
    return False


def _no_idea(text: str) -> bool:
    return _has_any(
        text,
        (
            "pas d idee",
            "pas encore d idee",
            "sans idee",
            "aucune idee",
            "pas une idee",
            "je n ai pas d idee",
            "je n'ai pas d idee",
            "idee precise",
            "sans idee precise",
        ),
    )


def infer_programme(text: str) -> Optional[str]:
    """Infer the best programme token from a conversation transcript.

    Rules are intentionally ordered. Earlier rules win over later, broader
    matches; this prevents common confusions such as CraftPreneur vs
    Digipreneur, Lalla Home vs CraftPreneur, and CFYE/Banque projets vs Tamwil.
    """
    t = _fold(text)
    if not t:
        return None

    # 1. Local priority.
    if _has_any(t, ("khemisset", "khemissat", "khmissat")):
        return "INDH_Khemisset"

    # 2. Cooperative / solidarity / marketplace.
    if _has_any(t, ("twiza", "marketplace solidaire")):
        return "Twiza_Market"
    # Une cooperative est par nature un collectif solidaire : le mot seul suffit
    # a recommander Twiza_Market. Exception : une PME existante visant le B2B/B2G
    # releve de Wajed (regle 5), on ne court-circuite donc pas ce cas.
    if "cooperative" in t and not _has_any(t, ("pme", "b2b", "b2g")):
        return "Twiza_Market"
    if "solidaire" in t and _has_any(t, ("marketplace", "vitrine", "ecosysteme", "collectif")):
        return "Twiza_Market"
    if "vitrine gratuite" in t and _has_any(t, ("artisan", "cooperative", "solidaire")):
        return "Twiza_Market"

    # 3. Women at home / food / sewing.
    if "lalla home" in t:
        return "Lalla_Home"
    if _has_any(t, ("femme au foyer", "femmes au foyer")):
        return "Lalla_Home"
    if _has_any(t, ("patisserie", "cuisine", "couture")) and _has_any(
        t, ("maison", "foyer", "voisine", "famille", "femme")
    ):
        return "Lalla_Home"

    # 4. Robotika.
    if _has_any(t, ("robotika", "robotique", "robotics")):
        return "Robotika"
    if "programmation" in t and _has_any(t, ("etudiant", "informatique", "tech", "formation pratique")):
        return "Robotika"

    # 5. Wajed.
    if "wajed" in t:
        return "Wajed"
    if _has_any(t, ("pme", "entreprise existe", "mon entreprise", "existe depuis")) and _has_any(
        t, ("b2b", "b2g", "contrat", "marches", "marche", "commercial")
    ):
        return "Wajed"
    if _has_any(t, ("contrats avec des entreprises", "marches b2b", "marches b2g")):
        return "Wajed"

    # 6. Fundpreneur INDH.
    if "fundpreneur" in t:
        return "Fundpreneur_INDH"
    if "indh" in t and _has_any(t, ("dossier", "fonds", "financement")) and _has_any(
        t, ("social", "communautaire", "communaute", "projet social")
    ):
        return "Fundpreneur_INDH"
    if _has_any(t, ("projet social", "communautaire")) and _has_any(t, ("dossier", "financement")):
        return "Fundpreneur_INDH"

    # 6 bis. INDH générique : mention de l'INDH sans déclencheur spécifique
    # (ni Khemisset règle 1, ni dossier/financement social règle 6). Un simple
    # « projet local rattaché à l'INDH » relève de l'accompagnement INDH de base.
    if "indh" in t:
        return "INDH"

    # 7. Banque projets: no idea or turnkey idea bank.
    if _has_any(t, ("banque projets", "banque de projets", "projet cle en main", "cle en main")):
        return "Banque_projets"
    if _no_idea(t) and _has_any(
        t,
        ("idee de projet", "projet innovant", "produits naturels", "cosmetique", "budget limite", "me lancer"),
    ):
        return "Banque_projets"

    # 8. Fikra: idea exists, needs validation/structure.
    if "fikra" in t:
        return "Fikra"
    if not _no_idea(t) and _has_any(t, ("idee", "startup", "concept", "ideation")) and _has_any(
        t, ("valider", "structurer", "phase d ideation", "par ou commencer", "commencer")
    ):
        return "Fikra"

    # 9. CFYE before generic financing.
    if "cfye" in t:
        return "CFYE"
    if (_age_18_35(t) or _has_any(t, ("jeune", "jeunes"))) and _has_any(
        t, ("diplome", "sans experience", "financement pour demarrer", "demarrer", "creer mon activite")
    ):
        return "CFYE"

    # 10. CraftPreneur: physical/artisanal product, workshop, online sales.
    if "craftpreneur" in t:
        return "CraftPreneur"
    if _has_any(t, ("artisan", "artisanat", "atelier", "produits artisanaux", "produit physique")) and _has_any(
        t, ("vendre en ligne", "vente en ligne", "boutique", "vente", "marketing", "commercialisation")
    ):
        return "CraftPreneur"

    # 11. Digipreneur: pure digital activity.
    craft_blockers = ("artisan", "artisanat", "atelier", "produit physique", "patisserie", "cuisine", "cooperative")
    if "digipreneur" in t:
        return "Digipreneur"
    if _has_any(t, ("services digitaux", "service digital", "reseaux sociaux", "business en ligne")):
        if not _has_any(t, craft_blockers):
            return "Digipreneur"
    if _has_any(t, ("digitaliser mon activite", "outils numeriques", "e commerce", "ecommerce")):
        if not _has_any(t, craft_blockers):
            return "Digipreneur"

    # 12. BoostJob: employment track, unless the user clearly wants to create a business.
    if "boostjob" in t or "boost job" in t:
        return "BoostJob"
    if _has_any(t, ("cherche un emploi", "emploi salarie", "poste", "cv", "entretien", "linkedin")) and not _has_any(
        t, ("creer mon activite", "creer ma propre activite", "entrepreneur", "financement pour demarrer")
    ):
        return "BoostJob"

    # 13. Generic structured financing.
    if "tamwil" in t:
        return "Tamwil"
    if _has_any(t, ("financement bancaire", "business plan", "investissement", "projet structure")):
        return "Tamwil"
    if "financement" in t and _has_any(t, ("structurer", "structure", "investissement")):
        return "Tamwil"

    return None


def recommendation_hint(text: str, user_turn: int) -> str:
    """Build a prompt hint for the chat chain."""
    token = infer_programme(text)
    if not token:
        return "Aucun programme determine par les regles metier pour l'instant."
    label = programme_label(token)
    reason = recommendation_reason(token)
    if user_turn == 5:
        return (
            f"Programme recommande par les regles metier: {label} ({token}). "
            f"En PHASE 2, annonce exactement ce programme et justifie brievement: {reason}"
        )
    if user_turn > 5:
        return (
            f"Programme le plus probable d'apres les regles metier: {label} ({token}). "
            f"Utilise-le si tu dois rappeler la recommandation. Raison: {reason}"
        )
    return (
        f"Programme probable interne: {label} ({token}). En PHASE 1, ne cite pas ce nom; "
        "utilise seulement cette information pour poser une bonne question de relance."
    )
