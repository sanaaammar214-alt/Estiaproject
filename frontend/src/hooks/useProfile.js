import { useCallback, useState } from "react";
import { analyzeProfile as apiAnalyzeProfile } from "../utils/api";

/**
 * Hook d'analyse du profil entrepreneur à partir de l'historique de chat.
 *
 * @returns {{
 *   profileData: object|null,
 *   isAnalyzing: boolean,
 *   analyzeProfile: (messages: Array, sessionId: string) => Promise<object|null>
 * }}
 */
export function useProfile() {
  const [profileData, setProfileData] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);

  /**
   * Convertit les messages internes du chat puis appelle /profile.
   * @param {Array} messages - Messages du hook useChat.
   * @param {string} sessionId
   */
  const analyzeProfile = useCallback(async (messages, sessionId) => {
    setIsAnalyzing(true);
    try {
      // On ne garde que les vrais échanges textuels (pas les cartes profil).
      const apiMessages = messages
        .filter((m) => m.text && m.type !== "profile")
        .map((m) => ({
          role: m.role === "user" ? "user" : "assistant",
          content: m.text,
        }));

      const data = await apiAnalyzeProfile(apiMessages, sessionId);
      setProfileData(data);
      return data;
    } catch (err) {
      console.error("[useProfile] échec de l'analyse :", err);
      return null;
    } finally {
      setIsAnalyzing(false);
    }
  }, []);

  return { profileData, isAnalyzing, analyzeProfile };
}
