// Couche d'accès à l'API backend (RAG Station A).
// Toute la communication réseau passe par ce module.

// URL de base lue depuis l'environnement Vite ; repli sur localhost en dev.
export const API_URL =
  import.meta.env.VITE_API_URL?.replace(/\/$/, "") || "http://localhost:8080";

const api = {
  async post(path, payload) {
    const res = await fetch(`${API_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const error = new Error(data?.error || `HTTP ${res.status}`);
      error.response = { data };
      throw error;
    }
    return { data };
  },
};

/**
 * Détecte si un texte est rédigé en arabe / darija (graphie arabe).
 * Utilisé pour activer l'affichage RTL des bulles du bot.
 * @param {string} text
 * @returns {boolean}
 */
export function isRtl(text) {
  if (!text) return false;
  // Plage Unicode des caractères arabes.
  return /[؀-ۿݐ-ݿ]/.test(text);
}

/**
 * Génère un identifiant de session unique.
 * @returns {string}
 */
export function createSessionId() {
  // crypto.randomUUID est dispo dans tous les navigateurs modernes ;
  // repli simple au cas où (contextes non sécurisés).
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return `sess-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

/**
 * Envoie un message au backend et renvoie la réponse normalisée.
 * @param {string} message  - Texte de l'utilisateur.
 * @param {string} sessionId - Identifiant de session courant.
 * @returns {Promise<{reply: string, sources: string[], session_id: string, language: string}>}
 */
export async function sendMessage(message, sessionId, language = "fr") {
  // Frontend uses "dar" internally; backend system prompt expects "darija".
  const lang = language === "dar" ? "darija" : language;
  const res = await fetch(`${API_URL}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, session_id: sessionId, language: lang }),
  });

  if (!res.ok) {
    // On remonte une erreur explicite ; le hook la transforme en message friendly.
    throw new Error(`Le serveur a répondu ${res.status}`);
  }

  const data = await res.json();
  return {
    reply: data.reply ?? data.answer ?? "",
    sources: Array.isArray(data.sources) ? data.sources : [],
    session_id: data.session_id ?? sessionId,
    language: data.language ?? "fr",
  };
}

/**
 * Analyse la conversation et renvoie le profil entrepreneur détecté.
 * @param {{role: string, content: string}[]} messages - Historique (role user/assistant).
 * @param {string} sessionId
 * @returns {Promise<object>} Profil { profil, secteur, besoin, ville, programme_recommande, raison, confiance }.
 */
export async function analyzeProfile(messages, sessionId) {
  const res = await fetch(`${API_URL}/profile`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ messages, session_id: sessionId }),
  });

  if (!res.ok) {
    throw new Error(`Analyse du profil échouée (${res.status})`);
  }
  return await res.json();
}

/**
 * Envoie une candidature (capture de prospect) au backend.
 * @param {{name: string, telephone: string, ville?: string|null, secteur?: string|null, message?: string|null, source?: string|null}} lead
 * @returns {Promise<{id: string, status: string}>}
 */
export async function submitLead(lead) {
  const res = await fetch(`${API_URL}/lead`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(lead),
  });

  if (!res.ok) {
    throw new Error(`Envoi de la candidature échoué (${res.status})`);
  }
  return await res.json();
}

// =============================================================================
// Tableau de bord ESTIA (Odoo CRM) — voir api/routes/odoo_dashboard.py
// =============================================================================

/**
 * Récupère les agrégats du tableau de bord (leads par pôle / programme / mois).
 * @returns {Promise<object>} { total_leads, leads_par_pole, leads_par_programme,
 *   leads_par_mois, taux_conversion, odoo_disponible }
 */
export async function fetchDashboardStats() {
  const res = await fetch(`${API_URL}/dashboard/stats`);
  if (!res.ok) {
    throw new Error(`Statistiques indisponibles (${res.status})`);
  }
  return await res.json();
}

/**
 * Récupère les derniers leads, filtrables par pôle et/ou programme.
 * @param {{limite?: number, pole?: string|null, programme?: string|null}} [params]
 *   - pole : « B2G » | « B2B/B2C » (avec slash) | « Twiza ».
 *   - programme : token (ex. « Fikra »).
 * @returns {Promise<{leads: object[], odoo_disponible: boolean}>}
 */
export async function fetchDashboardLeads({ limite = 50, pole = null, programme = null } = {}) {
  const params = new URLSearchParams({ limite: String(limite) });
  if (pole) params.set("pole", pole);
  if (programme) params.set("programme", programme);
  const res = await fetch(`${API_URL}/dashboard/leads?${params.toString()}`);
  if (!res.ok) {
    throw new Error(`Leads indisponibles (${res.status})`);
  }
  return await res.json();
}

/**
 * Récupère les prévisions et alertes du tableau de bord.
 * @returns {Promise<object>} { prevision_semaine_prochaine, programme_en_hausse,
 *   taux_conversion_prevu, tendance_mensuelle, leads_par_semaine, alertes, odoo_disponible }
 */
export async function fetchDashboardPredictions() {
  const res = await fetch(`${API_URL}/dashboard/predictions`);
  if (!res.ok) {
    throw new Error(`Prévisions indisponibles (${res.status})`);
  }
  return await res.json();
}

/**
 * Change l'étape d'un lead dans Odoo CRM et déclenche les notifications.
 *
 * Persiste le changement d'étape dans Odoo CRM (via POST /dashboard/leads/stage) et
 * déclenche les notifications transactionnelles (WhatsApp/Email).
 *
 * ⚠️ Validation locale : si odoo_lead_id est absent ou null, retourne immédiatement
 * { ok: false, skipped: true, error: "..." } pour éviter une erreur 422 côté backend.
 *
 * @param {{odoo_lead_id?: number|null, new_stage: string, name?: string|null,
 *   telephone?: string|null, email?: string|null, language?: string,
 *   programme?: string|null, opted_in_whatsapp?: boolean}} payload
 * @returns {Promise<{ok: boolean, skipped?: boolean, old_stage?: string, new_stage?: string,
 *   trigger?: string, notifications?: object, error?: string}>}
 */
export const changeLeadStage = async (payload) => {
  if (!payload.odoo_lead_id) {
    console.warn("changeLeadStage: pas d'odoo_lead_id, lead non synchronisé");
    return { ok: false, skipped: true, error: "Pas d'odoo_lead_id (lead non synchronisé Odoo)" };
  }
  try {
    const response = await api.post("/dashboard/leads/stage", payload);
    return response.data;
  } catch (error) {
    console.error("Erreur changement d'étape:", error);
    return { ok: false, error: error.response?.data?.error || error.message };
  }
};

/**
 * Génère un message marketing via ESTIA (repli « démo » côté backend si Claude indisponible).
 * @param {{type_message?: string, segment: string, programme: string, canal: string, langue?: string}} payload
 * @returns {Promise<{message: string, objet: string, cta: string, source: string}>}
 */
export async function generateMarketingMessage({ type_message, segment, programme, canal, langue } = {}) {
  const res = await fetch(`${API_URL}/dashboard/marketing/message`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    // Défauts alignés sur MarketingRequest (backend) : type "Promotion" et langue "fr".
    body: JSON.stringify({
      type_message: type_message || "Promotion",
      segment,
      programme,
      canal,
      langue: langue || "fr",
    }),
  });
  if (!res.ok) {
    throw new Error(`Génération du message échouée (${res.status})`);
  }
  return await res.json();
}

/**
 * Diffuse une campagne marketing en masse (WhatsApp ou Email).
 * @param {{message: {message: string, objet: string, cta: string},
 *   recipients: object[], canal: "whatsapp"|"email"}} payload
 * @returns {Promise<object>} { channel, total, sent, skipped, failed, disabled,
 *   results, notifications_disponibles }
 */
export async function sendCampaign(payload) {
  const res = await fetch(`${API_URL}/dashboard/marketing/send`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    throw new Error(`Envoi de la campagne échoué (${res.status})`);
  }
  return await res.json();
}
