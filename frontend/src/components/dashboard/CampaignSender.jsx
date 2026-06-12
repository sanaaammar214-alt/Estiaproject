// Envoi en masse d'une campagne marketing (WhatsApp / Email).
// Câble POST /dashboard/marketing/send. Conformité Meta : sans opt-in WhatsApp,
// le destinataire ressort en « Ignoré » (skipped) — comportement attendu, pas une erreur.
import { useState } from "react";
import { sendCampaign } from "../../utils/api";
import { PROGRAMMES, label } from "../../utils/programmes";

const LANGUES = [
  { id: "fr", label: "Français" },
  { id: "ar", label: "Arabe" },
  { id: "darija", label: "Darija" },
];

const ligneVide = () => ({
  name: "", telephone: "", email: "", language: "fr",
  programme: PROGRAMMES[0], opted_in_whatsapp: false, in_24h_window: false,
});

const inputClass =
  "w-full rounded-md border border-border bg-surface px-2.5 py-1.5 text-xs text-text focus:border-accent focus:outline-none";

/**
 * @param {{message: {message: string, objet: string, cta: string}|null}} props
 *   message : le texte généré par le MarketingGenerator (null tant que rien n'est généré).
 */
export function CampaignSender({ message }) {
  const [canal, setCanal] = useState("whatsapp");
  const [recipients, setRecipients] = useState([ligneVide()]);
  const [sending, setSending] = useState(false);
  const [summary, setSummary] = useState(null);

  const patchRow = (i, patch) =>
    setRecipients((rows) => rows.map((r, j) => (j === i ? { ...r, ...patch } : r)));
  const addRow = () => setRecipients((rows) => [...rows, ligneVide()]);
  const removeRow = (i) => setRecipients((rows) => rows.filter((_, j) => j !== i));

  const handleSend = async () => {
    if (!message) return;
    setSending(true);
    setSummary(null);
    try {
      const data = await sendCampaign({
        message: { message: message.message, objet: message.objet, cta: message.cta },
        recipients,
        canal,
      });
      setSummary(data);
    } catch {
      // Dégradation gracieuse : couche notifications indisponible.
      setSummary({
        channel: canal, total: recipients.length, sent: 0, skipped: 0,
        failed: 0, disabled: recipients.length, notifications_disponibles: false,
      });
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="rounded-lg border border-border bg-surface p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-text">Envoi de campagne</h3>
          <p className="mt-1 text-sm text-muted">
            Diffuse le message généré ci-dessus à une liste de destinataires.
          </p>
        </div>
        {/* Canal */}
        <div className="flex overflow-hidden rounded-lg border border-border">
          {["whatsapp", "email"].map((c) => (
            <button
              key={c}
              type="button"
              onClick={() => setCanal(c)}
              className={`px-4 py-2 text-xs font-medium capitalize transition-colors motion-reduce:transition-none ${
                canal === c ? "bg-accent text-white" : "bg-surface text-muted hover:bg-surface-2"
              }`}
            >
              {c === "whatsapp" ? "WhatsApp" : "Email"}
            </button>
          ))}
        </div>
      </div>

      {!message && (
        <p className="mt-4 rounded-lg bg-surface-2 px-3 py-2 text-xs text-muted-2">
          Générez d'abord un message avec ESTIA — il sera diffusé tel quel.
        </p>
      )}

      {/* Éditeur de destinataires */}
      <div className="mt-4 space-y-2">
        {recipients.map((r, i) => (
          <div key={i} className="grid grid-cols-2 gap-2 rounded-lg border border-border p-3 sm:grid-cols-12">
            <input className={`${inputClass} sm:col-span-3`} placeholder="Nom" value={r.name}
              onChange={(e) => patchRow(i, { name: e.target.value })} />
            <input className={`${inputClass} sm:col-span-2`} placeholder="Téléphone" value={r.telephone}
              onChange={(e) => patchRow(i, { telephone: e.target.value })} />
            <input className={`${inputClass} sm:col-span-3`} placeholder="Email" value={r.email}
              onChange={(e) => patchRow(i, { email: e.target.value })} />
            <select className={`${inputClass} sm:col-span-2`} value={r.language}
              onChange={(e) => patchRow(i, { language: e.target.value })}>
              {LANGUES.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
            </select>
            <select className={`${inputClass} sm:col-span-2`} value={r.programme}
              onChange={(e) => patchRow(i, { programme: e.target.value })}>
              {PROGRAMMES.map((p) => <option key={p} value={p}>{label(p)}</option>)}
            </select>
            <label className="flex items-center gap-1.5 text-xs text-muted sm:col-span-5">
              <input type="checkbox" checked={r.opted_in_whatsapp}
                onChange={(e) => patchRow(i, { opted_in_whatsapp: e.target.checked })} />
              Opt-in WhatsApp
            </label>
            <label className="flex items-center gap-1.5 text-xs text-muted sm:col-span-5">
              <input type="checkbox" checked={r.in_24h_window}
                onChange={(e) => patchRow(i, { in_24h_window: e.target.checked })} />
              Fenêtre 24h
            </label>
            {recipients.length > 1 && (
              <button type="button" onClick={() => removeRow(i)}
                className="text-xs text-muted-2 hover:text-accent sm:col-span-2">
                Retirer ✕
              </button>
            )}
          </div>
        ))}
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-3">
        <button type="button" onClick={addRow}
          className="rounded-lg border border-border px-3 py-2 text-xs font-medium text-muted transition-colors hover:border-accent hover:text-accent motion-reduce:transition-none">
          + Ajouter un destinataire
        </button>
        <button type="button" onClick={handleSend} disabled={!message || sending}
          className="rounded-full bg-accent px-6 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-accent-hover disabled:opacity-50 motion-reduce:transition-none">
          {sending ? "Envoi…" : `Envoyer la campagne (${recipients.length})`}
        </button>
      </div>

      {/* Bilan d'envoi */}
      {summary && (
        <div className="mt-5 border-t border-border pt-4">
          <div className="flex flex-wrap gap-2">
            <SummaryBadge label="Envoyés" value={summary.sent} cls="bg-[#E6F7F0] text-[#067647]" />
            <SummaryBadge label="Ignorés" value={summary.skipped} cls="bg-[#FFF4E5] text-[#B45309]" />
            <SummaryBadge label="Échecs" value={summary.failed} cls="bg-[#FDECEC] text-[#B42318]" />
            <SummaryBadge label="Désactivés" value={summary.disabled} cls="bg-surface-2 text-muted" />
          </div>
          <p className="mt-3 text-xs text-muted-2">
            ℹ️ Conformité Meta : un destinataire sans opt-in WhatsApp (ou hors fenêtre de 24 h sans
            modèle approuvé) est <strong>ignoré</strong> — c'est le comportement attendu, pas une erreur.
            {summary.notifications_disponibles === false &&
              " La couche notifications est actuellement désactivée (mode démo)."}
          </p>
        </div>
      )}
    </div>
  );
}

function SummaryBadge({ label, value, cls }) {
  return (
    <span className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${cls}`}>
      {label} : {value ?? 0}
    </span>
  );
}
