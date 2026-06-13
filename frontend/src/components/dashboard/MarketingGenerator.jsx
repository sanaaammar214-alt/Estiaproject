// Générateur de message marketing ESTIA (texte). Dégradation gracieuse :
// le backend renvoie source="demo" si l'API Claude est indisponible.
import { useState } from "react";
import AvatarSTIA from "../AvatarSTIA";
import { generateMarketingMessage } from "../../utils/api";
import { CANAUX, PROGRAMMES, SEGMENTS, TYPES_MESSAGE, label } from "../../utils/programmes";

const selectClass =
  "w-full rounded-lg border border-border bg-surface px-4 py-2.5 text-sm text-text focus:border-accent focus:outline-none";

/**
 * @param {{onGenerated?: (result: {message: string, objet: string, cta: string}) => void}} props
 *   onGenerated : remonte le message généré (réutilisé par CampaignSender).
 */
export function MarketingGenerator({ onGenerated }) {
  const [typeMessage, setTypeMessage] = useState(TYPES_MESSAGE[0]);
  const [segment, setSegment] = useState(SEGMENTS[0]);
  const [programme, setProgramme] = useState(PROGRAMMES[0]);
  const [canal, setCanal] = useState(CANAUX[0]);
  const [result, setResult] = useState(null);
  const [generating, setGenerating] = useState(false);
  const [copied, setCopied] = useState(false);

  const handleGenerate = async () => {
    setGenerating(true);
    setResult(null);
    setCopied(false);
    try {
      const data = await generateMarketingMessage({ type_message: typeMessage, segment, programme, canal });
      setResult(data);
      onGenerated?.(data);
    } catch {
      // Repli local (backend injoignable) : on le propage quand même pour que le
      // flux d'envoi de campagne reste démontrable en mode démo.
      const fallback = {
        objet: "ESTIA — votre opportunité Station A",
        message: "Bonjour ! Station A vous accompagne pas à pas dans votre projet. Répondez pour démarrer ! 🚀",
        cta: "Démarrer avec ESTIA",
        source: "demo",
      };
      setResult(fallback);
      onGenerated?.(fallback);
    } finally {
      setGenerating(false);
    }
  };

  const handleCopy = () => {
    if (!result) return;
    navigator.clipboard?.writeText(result.message || "");
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      {/* Formulaire */}
      <div className="rounded-lg border border-border bg-surface p-6">
        <h3 className="text-base font-semibold text-text">Générateur de message marketing</h3>
        <p className="mt-1 text-sm text-muted">
          ESTIA rédige un message adapté à votre segment, programme et canal.
        </p>

        <div className="mt-5 space-y-4">
          <div>
            <label className="mb-1.5 block text-sm font-medium text-muted">Type de message</label>
            <select className={selectClass} value={typeMessage} onChange={(e) => setTypeMessage(e.target.value)}>
              {TYPES_MESSAGE.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>
          <div>
            <label className="mb-1.5 block text-sm font-medium text-muted">Segment</label>
            <select className={selectClass} value={segment} onChange={(e) => setSegment(e.target.value)}>
              {SEGMENTS.map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
          </div>
          <div>
            <label className="mb-1.5 block text-sm font-medium text-muted">Programme cible</label>
            <select className={selectClass} value={programme} onChange={(e) => setProgramme(e.target.value)}>
              {PROGRAMMES.map((p) => <option key={p} value={p}>{label(p)}</option>)}
            </select>
          </div>
          <div>
            <label className="mb-1.5 block text-sm font-medium text-muted">Canal</label>
            <select className={selectClass} value={canal} onChange={(e) => setCanal(e.target.value)}>
              {CANAUX.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          <button
            type="button"
            onClick={handleGenerate}
            disabled={generating}
            className="w-full rounded-full bg-accent px-6 py-3 text-sm font-semibold text-white transition-colors hover:bg-accent-hover disabled:opacity-50 motion-reduce:transition-none"
          >
            {generating ? "Génération…" : "Générer avec ESTIA →"}
          </button>
        </div>
      </div>

      {/* Résultat */}
      <div className="rounded-lg border border-border bg-surface p-6">
        <div className="mb-3 flex items-center gap-2">
          <AvatarSTIA size={28} />
          <span className="text-sm font-bold text-accent">Message proposé par ESTIA</span>
          {result?.source === "demo" && (
            <span className="ml-auto rounded-full bg-accent-soft px-2.5 py-0.5 text-[11px] font-semibold text-accent">
              Mode démo
            </span>
          )}
        </div>

        {!result ? (
          <p className="text-sm text-muted-2">
            Choisissez vos critères puis cliquez sur « Générer avec ESTIA ».
          </p>
        ) : (
          <div className="space-y-3">
            <div>
              <p className="text-xs uppercase tracking-wide text-muted-2">Objet</p>
              <p className="text-sm font-semibold text-text">{result.objet}</p>
            </div>
            <div>
              <p className="text-xs uppercase tracking-wide text-muted-2">Message</p>
              <p className="whitespace-pre-wrap rounded-lg bg-surface-2 p-3 text-sm text-text">
                {result.message}
              </p>
            </div>
            <div>
              <p className="text-xs uppercase tracking-wide text-muted-2">Appel à l'action</p>
              <span className="inline-block rounded-full bg-accent px-4 py-1.5 text-sm font-semibold text-white">
                {result.cta}
              </span>
            </div>
            <button
              type="button"
              onClick={handleCopy}
              className="mt-2 rounded-full border border-border px-4 py-2 text-sm text-muted transition-colors hover:border-accent hover:text-accent motion-reduce:transition-none"
            >
              {copied ? "Copié ✓" : "Copier le message"}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
