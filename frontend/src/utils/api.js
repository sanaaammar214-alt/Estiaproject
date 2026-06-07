// Couche d'accès à l'API backend (RAG Station A).
// Toute la communication réseau passe par ce module.

// URL de base lue depuis l'environnement Vite ; repli sur localhost en dev.
export const API_URL =
  import.meta.env.VITE_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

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
export async function sendMessage(message, sessionId) {
  const res = await fetch(`${API_URL}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, session_id: sessionId }),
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
