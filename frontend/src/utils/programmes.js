// Référentiel métier ESTIA partagé par le tableau de bord (slicers, cross-filtering,
// graphiques). Source de vérité dupliquée depuis le backend pour le filtrage client.
//
// ⚠️ SOURCE : backend/odoo/crm.py (PROGRAMMES, POLE_BY_PROGRAMME).
// Garder ces deux fichiers synchronisés : toute évolution d'un programme ou de
// son pôle côté Python doit être répercutée ici.

/** Les 14 programmes (tokens alignés sur l'enum /profile et le CRM Odoo). */
export const PROGRAMMES = [
  "Fikra", "CFYE", "Tamwil", "Wajed", "INDH", "INDH_Khemisset", "Fundpreneur_INDH",
  "Lalla_Home", "CraftPreneur", "BoostJob", "Robotika", "Digipreneur",
  "Twiza_Market", "Banque_projets",
];

/**
 * Pôle analytique de chaque programme.
 * Recopie de backend/odoo/crm.py::POLE_BY_PROGRAMME.
 */
export const POLE_BY_PROGRAMME = {
  Fikra: "B2G", CFYE: "B2G", INDH: "B2G", INDH_Khemisset: "B2G",
  Fundpreneur_INDH: "B2G", Lalla_Home: "B2G", Robotika: "B2G",
  Tamwil: "B2B/B2C", Wajed: "B2B/B2C", BoostJob: "B2B/B2C", Digipreneur: "B2B/B2C",
  CraftPreneur: "Twiza",
};

/** Pôles analytiques (ordre = ordre d'affichage du donut). */
export const POLES = ["B2G", "B2B/B2C", "Twiza"];

/** Clé JSON renvoyée par /dashboard/stats pour chaque pôle (B2B/B2C -> B2B_B2C). */
export const POLE_JSON_KEY = { "B2G": "B2G", "B2B/B2C": "B2B_B2C", "Twiza": "Twiza" };

// --- Palette (alignée sur les tokens @theme de src/index.css) ----------------
export const ACCENT = "#E8611A";
export const TEAL = "#00A896";
export const BLUE = "#4A90D9";
export const NAVY = "#0D1B2A";
/** Couleur de chaque pôle, dans l'ordre de POLES. */
export const POLE_COLORS = [ACCENT, TEAL, BLUE];

/** Segments cibles pour le générateur marketing. */
export const SEGMENTS = [
  "Femmes entrepreneurs", "Jeunes 18-35", "Entrepreneurs tech",
  "Agriculteurs", "Artisans",
];

/** Canaux du générateur marketing (génération de texte). */
export const CANAUX = ["WhatsApp", "Email", "SMS"];

/**
 * Objectifs de communication du générateur marketing.
 * Pilote le ton et le but du message rédigé par ESTIA (voir backend
 * api/routes/odoo_dashboard.py::_MARKETING_SYSTEM et _fallback_marketing).
 */
export const TYPES_MESSAGE = [
  "Invitation",
  "Rappel",
  "Relance - données manquantes",
  "Félicitations",
  "Suivi",
  "Promotion",
];

/** Options du slicer Période (filtrage client des leads par date). */
export const PERIODES = [
  { id: "tout", label: "Tout" },
  { id: "30j", label: "30 derniers jours", jours: 30 },
  { id: "7j", label: "7 derniers jours", jours: 7 },
];

/**
 * Libellé lisible d'un token de programme (underscores -> espaces).
 * @param {string} token
 * @returns {string}
 */
export function label(token) {
  return (token || "").replace(/_/g, " ");
}

/**
 * Retourne le pôle d'un programme, qu'il soit fourni en token (« Lalla_Home »)
 * ou en libellé (« Lalla Home »). Renvoie null si inconnu.
 * @param {string} programme
 * @returns {string|null}
 */
export function poleForProgramme(programme) {
  if (!programme) return null;
  const token = programme.replace(/ /g, "_");
  return POLE_BY_PROGRAMME[token] || null;
}
