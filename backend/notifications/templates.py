"""Textes localisés (FR / AR / Darija) pour chaque déclencheur métier.

Conception : on garde **deux variantes** par déclencheur :

* ``text``  — corps libre (utilisé pour Email et WhatsApp en fenêtre 24h) ;
* ``template_name`` + ``template_params`` — pour les envois WhatsApp hors
  fenêtre 24h, où Meta exige un template pré-approuvé. Les noms ici
  doivent correspondre à des templates effectivement déclarés dans le
  Business Manager Meta (côté Station A). En l'absence de templates
  enregistrés, le service tombera sur ``status=skipped`` (cf. ``service.py``).

Les ``{nom}`` dans les chaînes sont remplis via ``str.format``.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple, TypedDict


class _Template(TypedDict, total=False):
    subject: str
    text: str
    template_name: str
    template_params: List[str]  # ordre = {{1}}, {{2}}, ...


# Langues supportées + fallback.
_LANGS = ("fr", "ar", "darija")
_DEFAULT_LANG = "fr"


def _resolve_lang(lang: Optional[str]) -> str:
    """Normalise la langue : seules fr/ar/darija sont supportées ; sinon fr."""
    lang = (lang or "").lower().strip()
    return lang if lang in _LANGS else _DEFAULT_LANG


# =============================================================================
# Confirmation de lead créé
# =============================================================================

_LEAD_CREATED: Dict[str, _Template] = {
    "fr": {
        "subject": "Station A — Votre demande a bien été reçue",
        "text": (
            "Bonjour {name},\n\n"
            "Merci pour votre intérêt pour le programme {programme} de Station A. "
            "Votre demande a bien été enregistrée — ESTIA reviendra vers vous très vite.\n\n"
            "À très bientôt,\n"
            "L'équipe Station A"
        ),
        "template_name": "lead_confirmation_fr",
        "template_params": ["name", "programme"],
    },
    "ar": {
        "subject": "Station A — تم استلام طلبك",
        "text": (
            "مرحبا {name}،\n\n"
            "شكرا على اهتمامك ببرنامج {programme} في Station A. "
            "تم تسجيل طلبك بنجاح، وسيتواصل معك فريقنا قريبا.\n\n"
            "تحياتنا،\n"
            "فريق Station A"
        ),
        "template_name": "lead_confirmation_ar",
        "template_params": ["name", "programme"],
    },
    "darija": {
        "subject": "Station A — توصلنا بطلبك",
        "text": (
            "السلام {name} 👋\n\n"
            "شكرا على الاهتمام ديالك ببرنامج {programme} ف Station A. "
            "توصلنا بطلبك مزيان، و غادي نرجعو ليك دغيا.\n\n"
            "تحياتنا،\n"
            "Station A"
        ),
        "template_name": "lead_confirmation_darija",
        "template_params": ["name", "programme"],
    },
}


# =============================================================================
# Changement d'étape CRM (transactionnel)
# =============================================================================

_STAGE_CHANGED: Dict[str, _Template] = {
    "fr": {
        "subject": "Station A — Votre dossier {programme} avance",
        "text": (
            "Bonjour {name},\n\n"
            "Votre dossier pour le programme {programme} est passé à l'étape : "
            "« {new_stage} ».\n\n"
            "Nous restons à votre disposition pour toute question.\n\n"
            "Station A"
        ),
        "template_name": "stage_changed_fr",
        "template_params": ["name", "programme", "new_stage"],
    },
    "ar": {
        "subject": "Station A — تحديث ملفك {programme}",
        "text": (
            "مرحبا {name}،\n\n"
            "ملفك الخاص ببرنامج {programme} انتقل إلى مرحلة: «{new_stage}».\n\n"
            "نحن في خدمتك لأي استفسار.\n\n"
            "Station A"
        ),
        "template_name": "stage_changed_ar",
        "template_params": ["name", "programme", "new_stage"],
    },
    "darija": {
        "subject": "Station A — كاين جديد ف ملفك {programme}",
        "text": (
            "أهلا {name} 👋\n\n"
            "الملف ديالك ف برنامج {programme} وصل لمرحلة جديدة: « {new_stage} ».\n\n"
            "إيلا عندك شي سؤال، حنا هنا.\n\n"
            "Station A"
        ),
        "template_name": "stage_changed_darija",
        "template_params": ["name", "programme", "new_stage"],
    },
}


# =============================================================================
# Campagne marketing (fallback générique si le dashboard ne fournit rien)
# =============================================================================

_CAMPAIGN: Dict[str, _Template] = {
    "fr": {
        "subject": "Station A — Une opportunité pour {programme}",
        "text": (
            "Bonjour {name}, le programme {programme} de Station A pourrait "
            "vous intéresser. Répondez à ce message pour en discuter avec ESTIA."
        ),
        "template_name": "campaign_generic_fr",
        "template_params": ["name", "programme"],
    },
    "ar": {
        "subject": "Station A — فرصة جديدة في {programme}",
        "text": (
            "مرحبا {name}، برنامج {programme} في Station A قد يهمك. "
            "أجب على هذه الرسالة للتحدث مع ESTIA."
        ),
        "template_name": "campaign_generic_ar",
        "template_params": ["name", "programme"],
    },
    "darija": {
        "subject": "Station A — فرصة ف {programme}",
        "text": (
            "السلام {name}! برنامج {programme} ف Station A يقدر يعجبك. "
            "جاوب على هاد الرسالة باش نهضرو مع ESTIA."
        ),
        "template_name": "campaign_generic_darija",
        "template_params": ["name", "programme"],
    },
}


def _render(tpl: _Template, context: Dict[str, str]) -> Tuple[str, str, str, List[str]]:
    """Applique ``context`` à un template et retourne (subject, text, template_name, params).

    Les paramètres positionnels Meta ({{1}}, {{2}}…) sont calculés depuis
    la liste ``template_params`` du template (ordre = ordre des positions).
    """
    safe_context = {k: str(v) if v is not None else "" for k, v in context.items()}

    subject = tpl.get("subject", "").format(**safe_context)
    text = tpl.get("text", "").format(**safe_context)
    template_name = tpl.get("template_name", "")
    param_keys = tpl.get("template_params", [])
    params = [safe_context.get(k, "") for k in param_keys]
    return subject, text, template_name, params


def render_lead_created(language: Optional[str], context: Dict[str, str]) -> Tuple[str, str, str, List[str]]:
    """Rendu du template « lead créé » dans la langue demandée (avec fallback FR)."""
    return _render(_LEAD_CREATED[_resolve_lang(language)], context)


def render_stage_changed(language: Optional[str], context: Dict[str, str]) -> Tuple[str, str, str, List[str]]:
    """Rendu du template « changement d'étape » dans la langue demandée."""
    return _render(_STAGE_CHANGED[_resolve_lang(language)], context)


def render_campaign(language: Optional[str], context: Dict[str, str]) -> Tuple[str, str, str, List[str]]:
    """Rendu du fallback de campagne (utilisé si le dashboard ne fournit pas de texte)."""
    return _render(_CAMPAIGN[_resolve_lang(language)], context)
