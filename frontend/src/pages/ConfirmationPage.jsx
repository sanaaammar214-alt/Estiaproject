import { useNavigate } from "react-router-dom";
import { useApp } from "../context/AppContext";
import AvatarSTIA from "../components/AvatarSTIA";
import logo from "../assets/logo.png";

/**
 * Page de succès après l'envoi d'une candidature.
 */
function ConfirmationPage() {
  const navigate = useNavigate();
  const { setProfile } = useApp();

  // Repart sur une conversation neuve (on oublie le profil précédent).
  const handleNewConversation = () => {
    setProfile(null);
    navigate("/chat");
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-bg-soft px-6 text-text">
      <div className="w-full max-w-md rounded-xl border border-border bg-surface p-8 text-center shadow-sm">
        {/* Logo + badge ESTIA */}
        <div className="mb-6 flex items-center justify-center gap-2">
          <AvatarSTIA size={32} />
          <img src={logo} alt="Station A" className="h-7 w-auto" />
          <span className="ml-1 rounded-full bg-accent px-2 py-0.5 text-[10px] font-semibold text-white">
            ESTIA
          </span>
        </div>

        {/* Icône succès (orange) */}
        <div className="mx-auto mb-6 flex h-16 w-16 items-center justify-center rounded-full bg-accent text-white">
          <svg
            viewBox="0 0 24 24"
            className="h-8 w-8"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.5"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M20 6 9 17l-5-5" />
          </svg>
        </div>

        <h1 className="text-2xl font-extrabold text-text">
          Candidature envoyée à Station A via ESTIA
        </h1>
        <p className="mt-3 text-sm leading-relaxed text-muted">
          Votre candidature a été reçue. Vous allez recevoir une confirmation
          par <span className="font-semibold text-text">WhatsApp et/ou Email</span>.
          Si votre dossier est présélectionné, un membre de notre équipe vous
          contactera par <span className="font-semibold text-text">téléphone</span> pour
          un entretien.
        </p>

        {/* Numéro de contact */}
        <a
          href="tel:0630360322"
          className="mt-6 inline-flex items-center gap-2 rounded-full border border-border bg-surface px-4 py-2.5 text-sm text-muted transition-colors hover:border-accent hover:text-accent"
        >
          <svg
            viewBox="0 0 24 24"
            className="h-4 w-4 text-accent"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92Z" />
          </svg>
          0630360322
        </a>

        {/* Nouvelle conversation */}
        <button
          type="button"
          onClick={handleNewConversation}
          className="mt-8 inline-flex w-full items-center justify-center gap-2 rounded-full
                     bg-accent px-5 py-3 text-sm font-semibold text-white
                     transition-colors hover:bg-accent-hover"
        >
          Nouvelle conversation
        </button>
      </div>
    </div>
  );
}

export default ConfirmationPage;
