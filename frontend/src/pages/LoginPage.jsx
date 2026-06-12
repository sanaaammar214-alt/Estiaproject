import { useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { Lock, Mail, LogIn, AlertCircle } from "lucide-react";

import logo from "../assets/logo.png";
import AvatarESTIA from "../components/AvatarESTIA";
import { useAuth } from "../context/AuthContext";

/**
 * Page de connexion au dashboard Station A.
 *
 * Authentification locale (mono-compte) ; le token est conservé en mémoire
 * React via AuthContext (jamais en localStorage). Voir context/AuthContext.jsx.
 */
function LoginPage() {
  const { login, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  // Déjà connecté → on saute la page de login.
  const redirectTo = location.state?.from ?? "/dashboard";
  if (isAuthenticated) {
    return <Navigate to={redirectTo} replace />;
  }

  const handleSubmit = (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    const res = login(email, password);
    setSubmitting(false);
    if (res.ok) {
      navigate(redirectTo, { replace: true });
    } else {
      setError(res.error);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-bg-soft px-4">
      <div className="w-full max-w-md">
        {/* En-tête : logo + badge ESTIA */}
        <div className="flex flex-col items-center mb-8">
          <img src={logo} alt="Station A" className="h-12 w-auto mb-4" />
          <div className="flex items-center gap-2">
            <AvatarESTIA size={26} />
            <span className="text-sm font-semibold text-navy">
              ESTIA · Dashboard Analytics
            </span>
          </div>
        </div>

        {/* Carte du formulaire */}
        <div className="bg-white rounded-2xl border border-border shadow-[0_8px_40px_rgba(13,27,42,0.08)] p-7">
          <h1 className="text-xl font-bold text-navy mb-1">Connexion</h1>
          <p className="text-sm text-muted mb-6">
            Espace réservé au manager Station A.
          </p>

          <form onSubmit={handleSubmit} className="space-y-4">
            {/* Email */}
            <div>
              <label htmlFor="email" className="block text-xs font-semibold text-navy mb-1.5">
                Email
              </label>
              <div className="relative">
                <Mail
                  size={16}
                  className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-2 pointer-events-none"
                />
                <input
                  id="email"
                  type="email"
                  autoComplete="username"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="admin@stationa.co"
                  className="w-full pl-10 pr-3 py-2.5 rounded-xl border border-border bg-surface-2 text-sm text-text focus:outline-none focus:border-accent focus:ring-2 focus:ring-accent-soft transition"
                />
              </div>
            </div>

            {/* Mot de passe */}
            <div>
              <label htmlFor="password" className="block text-xs font-semibold text-navy mb-1.5">
                Mot de passe
              </label>
              <div className="relative">
                <Lock
                  size={16}
                  className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-2 pointer-events-none"
                />
                <input
                  id="password"
                  type="password"
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••"
                  className="w-full pl-10 pr-3 py-2.5 rounded-xl border border-border bg-surface-2 text-sm text-text focus:outline-none focus:border-accent focus:ring-2 focus:ring-accent-soft transition"
                />
              </div>
            </div>

            {/* Message d'erreur */}
            {error && (
              <div className="flex items-center gap-2 rounded-xl bg-red-50 border border-red-200 px-3 py-2.5">
                <AlertCircle size={16} className="text-red-500 flex-shrink-0" />
                <span className="text-xs font-medium text-red-600">{error}</span>
              </div>
            )}

            {/* Bouton */}
            <button
              type="submit"
              disabled={submitting}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-accent hover:bg-accent-hover text-white font-semibold text-sm py-3 transition-colors disabled:opacity-60"
            >
              <LogIn size={16} />
              Se connecter
            </button>
          </form>
        </div>

        <p className="text-center text-[11px] text-muted-2 mt-6">
          Station A Corporation · ESTIA Analytics
        </p>
      </div>
    </div>
  );
}

export default LoginPage;
