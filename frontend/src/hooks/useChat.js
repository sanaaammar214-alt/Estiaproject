import { useCallback, useRef, useState } from "react";
import { createSessionId, isRtl, sendMessage as apiSendMessage } from "../utils/api";

// Message d'accueil affiché au démarrage de la conversation.
// On garde le français par défaut (langue détectée ensuite via les réponses backend).
const WELCOME_MESSAGE = {
  id: "welcome",
  role: "bot",
  text:
    "Bonjour ! Je suis ESTIA, l'assistante IA de Station A 👋 " +
    "Posez-moi vos questions sur les programmes, formations et financements !",
  sources: [],
  rtl: false,
};

/**
 * Hook qui gère l'état d'une conversation avec le backend RAG :
 * messages, identifiant de session, chargement et envoi.
 *
 * @returns {{
 *   messages: Array,
 *   sessionId: string,
 *   loading: boolean,
 *   sendMessage: (text: string) => Promise<void>,
 *   addProfileCard: (profile: object) => void
 * }}
 */
export function useChat() {
  const [messages, setMessages] = useState([WELCOME_MESSAGE]);
  const [loading, setLoading] = useState(false);

  // L'identifiant de session reste stable pendant toute la vie du composant.
  const sessionIdRef = useRef(createSessionId());

  // Ajoute un message à la liste.
  const append = useCallback((msg) => {
    setMessages((prev) => [...prev, msg]);
  }, []);

  /**
   * Envoie un message utilisateur, puis ajoute la réponse du bot.
   * @param {string} rawText
   */
  const sendMessage = useCallback(
    async (rawText) => {
      const text = rawText.trim();
      if (!text || loading) return;

      // 1. On affiche immédiatement le message de l'utilisateur.
      append({
        id: `u-${Date.now()}`,
        role: "user",
        text,
        sources: [],
        rtl: isRtl(text),
      });

      setLoading(true);
      try {
        // 2. Appel réseau.
        const data = await apiSendMessage(text, sessionIdRef.current);
        // On garde l'identifiant renvoyé par le serveur (cohérence de session).
        if (data.session_id) sessionIdRef.current = data.session_id;

        // 3. RTL si la langue détectée est arabe/darija ou si le texte est arabe.
        const rtl =
          data.language === "ar" ||
          data.language === "darija" ||
          isRtl(data.reply);

        append({
          id: `b-${Date.now()}`,
          role: "bot",
          text: data.reply || "Désolé, je n'ai pas de réponse pour le moment.",
          sources: data.sources,
          rtl,
          language: data.language,
        });
      } catch (err) {
        // 4. Erreur réseau / serveur : message convivial.
        append({
          id: `e-${Date.now()}`,
          role: "bot",
          text:
            "Oups, je n'arrive pas à joindre le serveur pour l'instant. " +
            "Vérifiez votre connexion ou réessayez dans un instant. 🙏",
          sources: [],
          rtl: false,
          isError: true,
        });
        // Trace technique pour le développement.
        console.error("[useChat] échec de l'envoi :", err);
      } finally {
        setLoading(false);
      }
    },
    [append, loading]
  );

  /**
   * Insère une bulle spéciale « profil détecté » dans la conversation.
   * @param {object} profile - Profil renvoyé par /profile.
   */
  const addProfileCard = useCallback(
    (profile) => {
      append({
        id: `profile-${Date.now()}`,
        role: "bot",
        type: "profile",
        profile,
      });
    },
    [append]
  );

  return {
    messages,
    sessionId: sessionIdRef.current,
    loading,
    sendMessage,
    addProfileCard,
  };
}
