import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

/**
 * Garde de route : protège l'accès au dashboard.
 *
 * - Token absent (ou session expirée) → redirection vers /login.
 * - Token présent et valide → affiche le composant enfant.
 *
 * @param {{ children: React.ReactNode }} props
 */
export function ProtectedRoute({ children }) {
  const { isAuthenticated } = useAuth();

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  return children;
}

export default ProtectedRoute;
