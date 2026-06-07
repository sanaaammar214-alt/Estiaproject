import AvatarSTIA from "./AvatarSTIA";

// Libellés lisibles pour les valeurs renvoyées par /profile.
const PROFIL_LABELS = {
  novice: "Entrepreneur novice",
  structure: "Entrepreneur structuré",
  operationnel: "Entrepreneur opérationnel",
};
const SECTEUR_LABELS = {
  agriculture: "Agriculture",
  textile: "Textile",
  tech: "Tech",
  artisanat: "Artisanat",
  commerce: "Commerce",
  autre: "Autre",
};
const BESOIN_LABELS = {
  financement: "Financement",
  formation: "Formation",
  accompagnement: "Accompagnement",
  marché: "Marché",
};

/**
 * Bulle spéciale affichée dans le chat après l'analyse du profil.
 * Design distinct : carte blanche, bordure accent + barre de confiance.
 *
 * @param {{ profile: object, onCandidater: () => void }} props
 */
function ProfileCard({ profile, onCandidater }) {
  const confiance = Math.round((profile?.confiance ?? 0) * 100);
  const lowConfidence = (profile?.confiance ?? 0) < 0.5;

  return (
    <div className="flex animate-message-in items-start gap-2">
      {/* Avatar du bot (ESTIA) */}
      <div className="shrink-0">
        <AvatarSTIA size={32} />
      </div>

      <div className="w-full max-w-[82%] rounded-xl border-2 border-accent bg-surface p-5 shadow-sm">
        {/* En-tête de la carte */}
        <div className="mb-3 flex items-center gap-2">
          <AvatarSTIA size={28} />
          <p className="text-sm font-bold text-accent">Profil détecté par ESTIA</p>
        </div>

        {lowConfidence ? (
          /* Confiance trop faible : on invite à poursuivre la conversation. */
          <p className="text-sm leading-relaxed text-muted">
            Continuez la conversation pour affiner votre profil. Donnez-moi plus
            de détails sur votre projet, votre secteur ou votre besoin. 🙂
          </p>
        ) : (
          <>
            {/* Profil + programme recommandé */}
            <p className="text-base font-semibold text-text">
              {PROFIL_LABELS[profile.profil] || "Profil entrepreneur"}
            </p>

            {profile.programme_recommande && (
              <p className="mt-1 text-sm text-muted">
                Programme recommandé :{" "}
                <span className="ml-1 inline-flex items-center rounded-full bg-accent-soft px-3 py-0.5 text-sm font-semibold text-accent">
                  {profile.programme_recommande.replace(/_/g, " ")}
                </span>
              </p>
            )}

            {/* Secteur · Ville · Besoin (tags) */}
            <div className="mt-3 flex flex-wrap gap-2 text-xs">
              {profile.secteur && (
                <span className="rounded-full bg-surface-2 px-3 py-1 text-muted">
                  Secteur : {SECTEUR_LABELS[profile.secteur] || profile.secteur}
                </span>
              )}
              {profile.ville && (
                <span className="rounded-full bg-surface-2 px-3 py-1 text-muted">
                  Ville : {profile.ville}
                </span>
              )}
              {profile.besoin && (
                <span className="rounded-full bg-surface-2 px-3 py-1 text-muted">
                  Besoin : {BESOIN_LABELS[profile.besoin] || profile.besoin}
                </span>
              )}
            </div>

            {/* Raison (explication courte du modèle) */}
            {profile.raison && (
              <p className="mt-3 text-xs italic leading-relaxed text-muted">
                {profile.raison}
              </p>
            )}
          </>
        )}

        {/* Barre de confiance */}
        <div className="mt-4">
          <div className="mb-1 flex items-center justify-between text-xs text-muted">
            <span>Confiance de l'analyse</span>
            <span className="font-semibold text-text">{confiance}%</span>
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full bg-border">
            <div
              className="h-full rounded-full bg-accent transition-all"
              style={{ width: `${confiance}%` }}
            />
          </div>
        </div>

        {/* Bouton de candidature (masqué si confiance faible) */}
        {!lowConfidence && (
          <button
            type="button"
            onClick={onCandidater}
            className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-full
                       bg-accent px-6 py-2 text-sm font-semibold text-white
                       transition-colors hover:bg-accent-hover"
          >
            Candidater maintenant
            <svg
              viewBox="0 0 24 24"
              className="h-4 w-4"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M5 12h14" />
              <path d="m12 5 7 7-7 7" />
            </svg>
          </button>
        )}
      </div>
    </div>
  );
}

export default ProfileCard;
