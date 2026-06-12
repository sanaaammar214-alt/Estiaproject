import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useApp } from "../context/AppContext";
import { submitLead } from "../utils/api";
import AvatarSTIA from "../components/AvatarSTIA";
import logo from "../assets/logo.png";

// Options des listes déroulantes (valeurs alignées sur l'API /profile).
const SECTEURS = [
  ["agriculture", "Agriculture"],
  ["textile", "Textile"],
  ["tech", "Tech"],
  ["artisanat", "Artisanat"],
  ["commerce", "Commerce"],
  ["autre", "Autre"],
];
// Programmes Station A (tokens alignés sur le CRM Odoo).
const PROGRAMMES = [
  "Lalla_Home",
  "Dare",
  "Lalla_Home_2",
  "Robotika",
  "Green_Impulse",
  "CliMark",
  "Smart_Energie",
  "CFYE",
  "INDH_Khemisset",
  "Agri_Innov",
  "Eco_Artisan",
];

// Libellé lisible d'un programme : underscores -> espaces (Lalla_Home -> "Lalla Home").
const programmeLabel = (value) => (value || "").replace(/_/g, " ");

/**
 * Page de candidature : formulaire pré-rempli depuis le profil détecté.
 * Soumission -> POST /lead -> /confirmation.
 */
function CandidaturePage() {
  const navigate = useNavigate();
  const { profile } = useApp();

  // État du formulaire, pré-rempli quand le profil existe.
  const [form, setForm] = useState({
    name: "",
    telephone: "",
    email: profile?.email || "",
    ville: profile?.ville || "",
    secteur: profile?.secteur || "autre",
    programme: profile?.programme_recommande || "Lalla_Home",
    message: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  // Met à jour un champ du formulaire.
  const update = (key) => (e) =>
    setForm((prev) => ({ ...prev, [key]: e.target.value }));

  // Soumission de la candidature.
  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.name.trim() || !form.telephone.trim()) {
      setError("Le nom et le téléphone sont obligatoires.");
      return;
    }
    setSubmitting(true);
    setError("");
    try {
      await submitLead({
        name: form.name.trim(),
        telephone: form.telephone.trim(),
        email: form.email.trim() || null,
        ville: form.ville.trim() || null,
        secteur: form.secteur,
        programme: form.programme,
        // On conserve aussi le programme en clair dans le message (lisible dans Odoo).
        message: `Programme souhaité : ${programmeLabel(form.programme)}\n${form.message.trim()}`.trim(),
        source: "chatbot-candidature",
      });
      navigate("/confirmation");
    } catch (err) {
      console.error("[candidature] échec :", err);
      setError("Échec de l'envoi. Réessayez dans un instant.");
    } finally {
      setSubmitting(false);
    }
  };

  // Classe commune aux champs de saisie.
  const fieldClass =
    "w-full rounded-lg border border-border bg-surface px-4 py-3 text-sm text-text " +
    "placeholder:text-muted-2 focus:border-accent focus:outline-none";
  const labelClass = "mb-1.5 block text-sm font-medium text-muted";

  return (
    <div className="flex min-h-screen flex-col bg-bg text-text">
      {/* En-tête */}
      <header className="border-b border-border bg-surface">
        <div className="mx-auto flex w-full max-w-2xl items-center justify-between px-6 py-4">
          <span className="inline-flex items-center gap-2">
            <AvatarSTIA size={32} />
            <img src={logo} alt="Station A" className="h-7 w-auto" />
            <span className="ml-1 rounded-full bg-accent px-2 py-0.5 text-[10px] font-semibold text-white">
              ESTIA
            </span>
          </span>
          <Link
            to="/chat"
            className="rounded-full border border-border px-4 py-1.5 text-sm text-muted transition-colors hover:border-accent hover:text-accent"
          >
            Retour au chat
          </Link>
        </div>
      </header>

      <main className="mx-auto w-full max-w-2xl flex-1 px-6 pb-16 pt-8">
        <h1 className="text-2xl font-extrabold text-text sm:text-3xl">
          Votre candidature
        </h1>
        <p className="mt-2 text-sm text-muted">
          Vérifiez les informations pré-remplies et complétez vos coordonnées.
          L'équipe Station A vous recontactera.
        </p>

        <form
          onSubmit={handleSubmit}
          className="mt-8 space-y-5 rounded-xl border border-border bg-surface p-6 shadow-sm"
        >
          {/* Nom complet */}
          <div>
            <label className={labelClass} htmlFor="name">
              Nom complet *
            </label>
            <input
              id="name"
              type="text"
              value={form.name}
              onChange={update("name")}
              placeholder="Votre nom et prénom"
              className={fieldClass}
              autoComplete="name"
            />
          </div>

          {/* Téléphone */}
          <div>
            <label className={labelClass} htmlFor="telephone">
              Téléphone *
            </label>
            <input
              id="telephone"
              type="tel"
              value={form.telephone}
              onChange={update("telephone")}
              placeholder="06 XX XX XX XX"
              className={fieldClass}
              autoComplete="tel"
            />
          </div>

          {/* Email */}
          <div>
            <label className={labelClass} htmlFor="email">
              Email
            </label>
            <input
              id="email"
              type="email"
              value={form.email}
              onChange={update("email")}
              placeholder="vous@exemple.com"
              className={fieldClass}
              autoComplete="email"
            />
          </div>

          {/* Ville + Secteur sur une ligne (responsive) */}
          <div className="grid gap-5 sm:grid-cols-2">
            <div>
              <label className={labelClass} htmlFor="ville">
                Ville
              </label>
              <input
                id="ville"
                type="text"
                value={form.ville}
                onChange={update("ville")}
                placeholder="Votre ville"
                className={fieldClass}
              />
            </div>
            <div>
              <label className={labelClass} htmlFor="secteur">
                Secteur
              </label>
              <select
                id="secteur"
                value={form.secteur}
                onChange={update("secteur")}
                className={fieldClass}
              >
                {SECTEURS.map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Programme souhaité */}
          <div>
            <label className={labelClass} htmlFor="programme">
              Programme souhaité
            </label>
            <select
              id="programme"
              value={form.programme}
              onChange={update("programme")}
              className={fieldClass}
            >
              {PROGRAMMES.map((p) => (
                <option key={p} value={p}>
                  {programmeLabel(p)}
                </option>
              ))}
            </select>
          </div>

          {/* Message libre */}
          <div>
            <label className={labelClass} htmlFor="message">
              Message (optionnel)
            </label>
            <textarea
              id="message"
              rows={4}
              value={form.message}
              onChange={update("message")}
              placeholder="Décrivez brièvement votre projet…"
              className={`${fieldClass} resize-none`}
            />
          </div>

          {/* Erreur éventuelle */}
          {error && (
            <p className="rounded-lg border border-red-300 bg-red-50 px-4 py-2 text-sm text-red-600">
              {error}
            </p>
          )}

          {/* Actions */}
          <div className="flex flex-col gap-3 sm:flex-row-reverse">
            <button
              type="submit"
              disabled={submitting}
              className="inline-flex flex-1 items-center justify-center gap-2 rounded-full
                         bg-accent px-5 py-3 text-sm font-semibold text-white
                         transition-colors hover:bg-accent-hover
                         disabled:cursor-not-allowed disabled:opacity-50"
            >
              {submitting ? "Envoi en cours…" : "Envoyer ma candidature"}
            </button>
            <Link
              to="/chat"
              className="inline-flex flex-1 items-center justify-center rounded-full
                         border border-border px-5 py-3 text-sm text-muted
                         transition-colors hover:border-accent hover:text-accent"
            >
              Retour au chat
            </Link>
          </div>
        </form>
      </main>
    </div>
  );
}

export default CandidaturePage;
