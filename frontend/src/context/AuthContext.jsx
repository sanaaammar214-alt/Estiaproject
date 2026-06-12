import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";

/**
 * Contexte d'authentification du dashboard Station A.
 *
 * ⚠️ Le token est conservé UNIQUEMENT en mémoire React (jamais en localStorage /
 * sessionStorage / cookie). Conséquence assumée : un rechargement de page
 * déconnecte l'utilisateur — c'est le comportement attendu pour ce périmètre.
 *
 * Authentification locale (mono-compte) validée contre les variables Vite
 * VITE_ADMIN_EMAIL / VITE_ADMIN_PASSWORD. La session expire après 8 heures.
 */
const AuthContext = createContext(null);

// Durée de vie d'une session : 8 heures (en millisecondes).
const SESSION_TTL_MS = 8 * 60 * 60 * 1000;

/** Génère un token opaque de session (mémoire seulement, pas un JWT signé). */
function makeToken() {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return `tok-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

export function AuthProvider({ children }) {
  // { token, expiresAt } | null. expiresAt = timestamp epoch (ms).
  const [session, setSession] = useState(null);
  const timerRef = useRef(null);

  const logout = useCallback(() => {
    if (timerRef.current) {
      clearTimeout(timerRef.current);
      timerRef.current = null;
    }
    setSession(null);
  }, []);

  /**
   * Tente une connexion. Retourne { ok: true } ou { ok: false, error }.
   * @param {string} email
   * @param {string} password
   */
  const login = useCallback((email, password) => {
    const adminEmail = import.meta.env.VITE_ADMIN_EMAIL;
    const adminPassword = import.meta.env.VITE_ADMIN_PASSWORD;

    const okEmail = (email || "").trim().toLowerCase() === (adminEmail || "").toLowerCase();
    const okPassword = (password || "") === (adminPassword || "");

    if (!okEmail || !okPassword) {
      return { ok: false, error: "Email ou mot de passe incorrect." };
    }

    setSession({ token: makeToken(), expiresAt: Date.now() + SESSION_TTL_MS });
    return { ok: true };
  }, []);

  // Programme l'expiration automatique de la session (8 h). Le timeout (clampé à
  // 0) garantit que `session` est remis à null à l'échéance — d'où la validité de
  // `isAuthenticated = Boolean(session)` sans relire l'horloge pendant le render.
  useEffect(() => {
    if (!session) return undefined;
    const delay = Math.max(0, session.expiresAt - Date.now());
    timerRef.current = setTimeout(logout, delay);
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current);
    };
  }, [session, logout]);

  const value = useMemo(
    () => ({
      token: session?.token ?? null,
      isAuthenticated: Boolean(session),
      login,
      logout,
    }),
    [session, login, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

/**
 * Accès au contexte d'authentification.
 * @returns {{ token: string|null, isAuthenticated: boolean, login: Function, logout: Function }}
 */
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth doit être utilisé à l'intérieur de <AuthProvider>.");
  }
  return ctx;
}
