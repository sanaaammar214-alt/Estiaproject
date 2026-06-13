// Données mockées du tableau de bord (mode démo si Odoo hors ligne).
// Réutilisées comme repli partout — c'est un argument de soutenance : le
// dashboard reste pleinement navigable backend éteint.

export const MOCK_STATS = {
  total_leads: 247,
  leads_par_pole: { B2G: 120, B2B_B2C: 85, Twiza: 42 },
  leads_par_programme: {
    Fikra: 60, CFYE: 30, Tamwil: 25, Wajed: 20, INDH: 35, Fundpreneur_INDH: 15,
    Lalla_Home: 22, CraftPreneur: 18, BoostJob: 12, Robotika: 10, Digipreneur: 8,
  },
  leads_par_mois: [
    { mois: "Janvier 2026", count: 28 }, { mois: "Février 2026", count: 41 },
    { mois: "Mars 2026", count: 53 }, { mois: "Avril 2026", count: 47 },
    { mois: "Mai 2026", count: 78 },
  ],
  taux_conversion: 0.23,
  odoo_disponible: false,
};

// Dates relatives à « aujourd'hui » pour que le slicer Période ait un effet visible en démo.
const jour = (n) => {
  const d = new Date();
  d.setDate(d.getDate() - n);
  return d.toISOString().slice(0, 10);
};

export const MOCK_LEADS = [
  {
    id: 9991,
    nom: "Ali Benani",
    telephone: "0612345678",
    email: "ali@example.com",
    programme: "Fikra",
    programme_token: "Fikra",
    pole: "B2G",
    ville: "Casablanca",
    date: "2026-06-10",
    statut: "Nouveau lead",
  },
  {
    id: 9992,
    nom: "Salma El Fassi",
    telephone: "0698765432",
    email: "salma@example.com",
    programme: "Twiza",
    programme_token: "Twiza",
    pole: "Twiza",
    ville: "Rabat",
    date: "2026-06-11",
    statut: "Qualifié par ESTIA",
  },
];

export const MOCK_CHATBOT_SESSIONS = [
  { session_id: "sess-3f8a1c2d", langue: "fr",     programme_detecte: "Fikra",        messages: 8,  ville: "Casablanca", date: jour(0) },
  { session_id: "sess-7b4e9d1a", langue: "ar",     programme_detecte: "Lalla Home",   messages: 5,  ville: "Rabat",      date: jour(0) },
  { session_id: "sess-2c6f0e5b", langue: "fr",     programme_detecte: "CFYE",         messages: 12, ville: "Marrakech",  date: jour(1) },
  { session_id: "sess-9a1d4f7c", langue: "darija", programme_detecte: "BoostJob",     messages: 4,  ville: "Fès",        date: jour(1) },
  { session_id: "sess-5e8b3a6d", langue: "fr",     programme_detecte: "Fikra",        messages: 7,  ville: "Tanger",     date: jour(2) },
  { session_id: "sess-4d2c7f9e", langue: "ar",     programme_detecte: "Tamwil",       messages: 9,  ville: "Salé",       date: jour(2) },
  { session_id: "sess-1b5a8c3f", langue: "fr",     programme_detecte: "Digipreneur",  messages: 6,  ville: "Casablanca", date: jour(3) },
  { session_id: "sess-8f6d2e4b", langue: "fr",     programme_detecte: "INDH",         messages: 11, ville: "Meknès",     date: jour(4) },
  { session_id: "sess-6e3b1d9a", langue: "ar",     programme_detecte: "Lalla Home",   messages: 3,  ville: "Rabat",      date: jour(5) },
  { session_id: "sess-0c9a5f2e", langue: "fr",     programme_detecte: "Wajed",        messages: 8,  ville: "Casablanca", date: jour(6) },
];

export const MOCK_PRED = {
  prevision_semaine_prochaine: 64,
  programme_en_hausse: { programme: "Lalla Home", croissance: 9 },
  taux_conversion_prevu: 0.23,
  tendance_mensuelle: MOCK_STATS.leads_par_mois,
  leads_par_semaine: [
    { semaine: "S-7", count: 38 }, { semaine: "S-6", count: 44 },
    { semaine: "S-5", count: 41 }, { semaine: "S-4", count: 52 },
    { semaine: "S-3", count: 49 }, { semaine: "S-2", count: 58 },
    { semaine: "S-1", count: 61 }, { semaine: "S-0", count: 66 },
  ],
  alertes: [{ niveau: "vert", message: "Tendance saine, aucun signal d'alerte." }],
  odoo_disponible: false,
};
