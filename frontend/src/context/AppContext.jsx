import { createContext, useContext, useState } from "react";

/**
 * Contexte applicatif global.
 * Sert surtout à partager le profil détecté entre /chat et /candidature.
 */
const AppContext = createContext(null);

/**
 * Fournisseur de contexte : englobe toute l'application (voir App.jsx).
 */
export function AppProvider({ children }) {
  // Profil entrepreneur extrait par /profile (null tant qu'il n'existe pas).
  const [profile, setProfile] = useState(null);

  return (
    <AppContext.Provider value={{ profile, setProfile }}>
      {children}
    </AppContext.Provider>
  );
}

/**
 * Accès pratique au contexte applicatif.
 * @returns {{ profile: object|null, setProfile: Function }}
 */
export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) {
    throw new Error("useApp doit être utilisé à l'intérieur de <AppProvider>.");
  }
  return ctx;
}
