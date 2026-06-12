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

from collections import defaultdict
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


# =============================================================================
# Présélection lead (checklist documents + lien Calendly)
# =============================================================================

_LEAD_QUALIFIED: Dict[str, _Template] = {
    "fr": {
        "subject": "Station A — Votre dossier {programme} a été présélectionné ✓",
        "text": (
            "Bonjour {name},\n\n"
            "Félicitations ! Votre dossier pour le programme {programme}\n"
            "a été présélectionné par notre équipe.\n\n"
            "Pour préparer votre entretien téléphonique, merci de rassembler\n"
            "les documents suivants :\n\n"
            "📄 CIN ou Passeport (copie)\n"
            "📄 CV ou présentation de votre projet (1-2 pages)\n"
            "📄 Justificatif de domicile\n"
            "{documents_specifiques}\n\n"
            "Planifiez votre entretien ici : {calendly_url}\n\n"
            "Notre équipe vous contactera dans les 48h pour confirmer\n"
            "le créneau et vous guider sur la suite du processus.\n\n"
            "À très bientôt,\n"
            "L'équipe Station A"
        ),
        "template_name": "lead_qualified_fr",
        "template_params": ["name", "programme", "calendly_url"],
    },
    "ar": {
        "subject": "Station A — تم اختيار ملفك في برنامج {programme} ✓",
        "text": (
            "مرحبا {name}،\n\n"
            "تهانينا! تم اختيار ملفك لبرنامج {programme} من طرف فريقنا.\n\n"
            "للتحضير لمقابلتك الهاتفية، يرجى تجميع الوثائق التالية:\n\n"
            "📄 البطاقة الوطنية أو جواز السفر (نسخة)\n"
            "📄 السيرة الذاتية أو تقديم مشروعك\n"
            "📄 إثبات الإقامة\n"
            "{documents_specifiques}\n\n"
            "حدد موعد مقابلتك هنا: {calendly_url}\n\n"
            "سيتصل بك فريقنا خلال 48 ساعة لتأكيد الموعد.\n\n"
            "فريق Station A"
        ),
        "template_name": "lead_qualified_ar",
        "template_params": ["name", "programme", "calendly_url"],
    },
    "darija": {
        "subject": "Station A — تم قبول ملفك ف برنامج {programme} ✓",
        "text": (
            "أهلا {name} 👋\n\n"
            "مبروك! الملف ديالك ف برنامج {programme} تم قبولو من طرف الفريق ديالنا.\n\n"
            "باش تحضر للمقابلة التيليفونية، جمع هاد الوثائق:\n\n"
            "📄 CIN ولا Passeport (نسخة)\n"
            "📄 CV ولا تقديم للمشروع ديالك\n"
            "📄 إثبات السكن\n"
            "{documents_specifiques}\n\n"
            "حدد الميعاد ديالك هنا: {calendly_url}\n\n"
            "الفريق ديالنا غادي يتصل بيك خلال 48 ساعة.\n\n"
            "Station A"
        ),
        "template_name": "lead_qualified_darija",
        "template_params": ["name", "programme", "calendly_url"],
    },
}


def _render(tpl: _Template, context: Dict[str, str]) -> Tuple[str, str, str, List[str]]:
    """Applique ``context`` à un template et retourne (subject, text, template_name, params).

    Les paramètres positionnels Meta ({{1}}, {{2}}…) sont calculés depuis
    la liste ``template_params`` du template (ordre = ordre des positions).
    """
    # defaultdict(str) : une clé manquante rend "" au lieu de lever KeyError, et
    # format_map ne réinterprète pas les valeurs (un {…} dans une valeur reste littéral).
    safe_context = defaultdict(str, {k: str(v) if v is not None else "" for k, v in context.items()})

    subject = tpl.get("subject", "").format_map(safe_context)
    text = tpl.get("text", "").format_map(safe_context)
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


def render_lead_qualified(language: Optional[str], context: Dict[str, str]) -> Tuple[str, str, str, List[str]]:
    """Rendu du template « présélection » (checklist + Calendly) dans la langue demandée."""
    return _render(_LEAD_QUALIFIED[_resolve_lang(language)], context)
