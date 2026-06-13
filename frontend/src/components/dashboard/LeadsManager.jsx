/**
 * LeadsManager — bloc d'automatisation du pipeline Station A.
 *
 * Remplace l'interface Odoo pour le manager : tableau complet des leads ESTIA
 * avec filtres (pôle / programme / étape), recherche (nom ou téléphone),
 * changement d'étape par ligne, notification automatique associée et export CSV.
 *
 * Autonome : récupère ses propres leads via /dashboard/leads, et bascule sur
 * MOCK_LEADS en mode démo (Odoo hors ligne) pour rester pleinement navigable.
 */
import { useCallback, useEffect, useMemo, useState } from "react";
import { Download, Search, RefreshCw } from "lucide-react";
import toast from "react-hot-toast";

import { changeLeadStage, fetchDashboardLeads } from "../../utils/api";
import { PROGRAMMES, POLES, label } from "../../utils/programmes";
import { MOCK_LEADS } from "../../utils/dashboardMocks";

// ── Étapes du pipeline CRM (ordre + badge coloré) ──────────────────────────────
// `value` = nom canonique Odoo (envoyé à /dashboard/leads/stage) ; `label` = court.
const STAGES = [
  { value: "Nouveau lead",           label: "Nouveau",       bg: "rgba(100,116,139,0.12)", color: "#555555" }, // gris
  { value: "Qualifié par ESTIA",     label: "Qualifié",      bg: "rgba(55,138,221,0.18)",  color: "#378ADD" }, // bleu
  { value: "En cours de traitement", label: "En traitement", bg: "rgba(243,156,18,0.18)",  color: "#F39C12" }, // orange
  { value: "Inscrit au programme",   label: "Inscrit",       bg: "rgba(127,119,221,0.18)", color: "#7F77DD" }, // violet
  { value: "Converti",               label: "Converti",      bg: "rgba(22,163,74,0.12)",   color: "#16a34a" }, // vert
];

const STAGE_BY_VALUE = Object.fromEntries(STAGES.map((s) => [s.value, s]));

/** Normalise diverses orthographes d'étape vers une valeur canonique connue. */
function canonStage(statut) {
  if (!statut) return "Nouveau lead";
  if (STAGE_BY_VALUE[statut]) return statut;
  const short = STAGES.find((s) => s.label.toLowerCase() === statut.toLowerCase());
  return short ? short.value : statut;
}

function StageBadge({ statut }) {
  const s = STAGE_BY_VALUE[canonStage(statut)] ??
    { label: statut, bg: "rgba(100,116,139,0.18)", color: "#94a3b8" };
  return (
    <span
      className="px-2 py-0.5 rounded-full text-[10px] font-semibold whitespace-nowrap"
      style={{ background: s.bg, color: s.color }}
    >
      {s.label}
    </span>
  );
}

/** Petit <select> réutilisable, stylé cohérent avec le dashboard sombre. */
function Select({ value, onChange, children, className = "", title }) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      title={title}
      className={`rounded-lg border px-2.5 py-1.5 text-xs focus:outline-none cursor-pointer ${className}`}
      style={{
        background:  "var(--db-surface-hover)",
        borderColor: "var(--db-border)",
        color:       "var(--db-text)",
      }}
    >
      {children}
    </select>
  );
}

/** Construit + télécharge un CSV à partir des leads visibles. */
function exportCsv(leads) {
  const headers = ["Nom", "Téléphone", "Email", "Programme", "Pôle", "Ville", "Date", "Statut"];
  const esc = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const rows = leads.map((l) =>
    [l.nom, l.telephone, l.email, l.programme, l.pole, l.ville, l.date, canonStage(l.statut)]
      .map(esc)
      .join(",")
  );
  // BOM pour qu'Excel ouvre l'UTF-8 (accents) correctement.
  const csv = "﻿" + [headers.map(esc).join(","), ...rows].join("\r\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `leads_stationa_${new Date().toISOString().slice(0, 10)}.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

const TH = "px-3 py-2 text-[10px] font-semibold uppercase tracking-widest";

function formatNotificationToast(notifications = {}) {
  const entries = Object.entries(notifications).filter(([, result]) => result?.status);
  const sent = entries
    .filter(([, result]) => result.status === "sent")
    .map(([channel]) => channel);
  const blocked = entries
    .filter(([, result]) => ["skipped", "disabled"].includes(result.status))
    .map(([channel]) => channel);
  const failed = entries
    .filter(([, result]) => result.status === "failed")
    .map(([channel]) => channel);

  if (sent.length) {
    return `Étape mise à jour. Notification envoyée : ${sent.join(", ")}.`;
  }
  if (failed.length) {
    return `Étape mise à jour, mais notification en échec : ${failed.join(", ")}.`;
  }
  if (blocked.length) {
    return `Étape mise à jour. Notification non envoyée : ${blocked.join(", ")}.`;
  }
  return "Étape mise à jour. Notifications traitées.";
}

/**
 * @param {{ demo?: boolean }} props
 *   demo : true si Odoo est hors ligne → on travaille sur MOCK_LEADS.
 */
export function LeadsManager({ demo = false }) {
  const [rawLeads, setRawLeads] = useState(demo ? MOCK_LEADS : []);
  const [loading,  setLoading]  = useState(!demo);
  const [pole,     setPole]     = useState("");      // "" = tous
  const [programme, setProgramme] = useState("");    // token, "" = tous
  const [stage,    setStage]    = useState("");      // valeur canonique, "" = toutes
  const [search,   setSearch]   = useState("");
  const [busyId,   setBusyId]   = useState(null);    // ligne en cours de mise à jour

  // ── Récupération des leads (filtres pôle/programme côté serveur) ───────────
  useEffect(() => {
    let cancelled = false;
    (async () => {
      if (demo) {
        if (!cancelled) { setRawLeads(MOCK_LEADS); setLoading(false); }
        return;
      }
      setLoading(true);
      try {
        const res = await fetchDashboardLeads({
          limite:    200,
          pole:      pole || null,
          programme: programme || null,
        });
        if (!cancelled) setRawLeads(res?.leads?.length ? res.leads : []);
      } catch {
        if (!cancelled) setRawLeads(MOCK_LEADS);
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [demo, pole, programme]);

  // ── Filtrage client (pôle/programme en démo + étape + recherche partout) ───
  const leads = useMemo(() => {
    const q = search.trim().toLowerCase();
    return rawLeads.filter((l) => {
      if (demo && pole && l.pole !== pole) return false;
      if (demo && programme && l.programme.replace(/ /g, "_") !== programme) return false;
      if (stage && canonStage(l.statut) !== stage) return false;
      if (q) {
        const inNom = (l.nom || "").toLowerCase().includes(q);
        const inTel = (l.telephone || "").toLowerCase().includes(q);
        if (!inNom && !inTel) return false;
      }
      return true;
    });
  }, [rawLeads, demo, pole, programme, stage, search]);

  // ── Changement d'étape (optimiste) ────────────────────────────────────────
  const onStageChange = useCallback(async (lead, newStage) => {
    const oldStage = canonStage(lead.statut);
    if (newStage === oldStage) return;
    const key = lead.id ?? lead.nom;
    setBusyId(key);
    // Mise à jour optimiste de l'affichage.
    setRawLeads((prev) =>
      prev.map((l) => (l === lead ? { ...l, statut: newStage } : l))
    );
    try {
      const result = await changeLeadStage({
        name:       lead.nom,
        telephone:  lead.telephone && lead.telephone !== "—" ? lead.telephone : null,
        email:      lead.email && lead.email !== "—" ? lead.email : null,
        programme:  lead.programme_token || (lead.programme || "").replace(/ /g, "_") || null,
        old_stage:  oldStage,
        new_stage:  newStage,
        odoo_lead_id: lead.id ?? null,
      });
      if (!result?.ok) {
        throw new Error(result?.error || "Changement d'étape non confirmé");
      }
      toast.success(formatNotificationToast(result.notifications));
    } catch (error) {
      toast.error(error.message || "Impossible de changer l'étape du lead");
      // Échec → revert.
      setRawLeads((prev) =>
        prev.map((l) => (l === lead || l.id === lead.id ? { ...l, statut: oldStage } : l))
      );
    } finally {
      setBusyId(null);
    }
  }, []);

  const resetFilters = () => { setPole(""); setProgramme(""); setStage(""); setSearch(""); };
  const hasFilters = pole || programme || stage || search;

  // ── Render ────────────────────────────────────────────────────────────────
  return (
    <div className="space-y-4">
      {/* ── Bandeau automatisation ──────────────────────────────── */}
      <div
        className="rounded-lg border px-4 py-2.5 flex items-center gap-2 text-[12px] font-medium"
        style={{
          background:  "rgba(243,156,18,0.07)",
          borderColor: "rgba(243,156,18,0.3)",
          color:       "var(--db-text-muted)",
        }}
      >
        <span style={{ color: "var(--db-accent)" }}>⚡</span>
        <span>
          <strong style={{ color: "var(--db-accent)" }}>Automatisation active</strong>
          {" "}— chaque changement de statut déclenche automatiquement une notification (email / WhatsApp) au lead.
        </span>
      </div>

      {/* ── Barre de filtres ─────────────────────────────────────── */}
      <div
        className="db-card rounded-xl border p-3 flex flex-wrap items-center gap-2.5"
        style={{ background: "var(--db-surface)", borderColor: "var(--db-border)" }}
      >
        {/* Recherche */}
        <div className="relative flex-1 min-w-[180px]">
          <Search
            size={13}
            className="absolute left-2.5 top-1/2 -translate-y-1/2 pointer-events-none"
            style={{ color: "var(--db-text-hint)" }}
          />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Rechercher par nom ou téléphone…"
            className="w-full pl-8 pr-3 py-1.5 rounded-lg border text-xs focus:outline-none"
            style={{
              background:  "var(--db-surface-hover)",
              borderColor: "var(--db-border)",
              color:       "var(--db-text)",
            }}
          />
        </div>

        {/* Filtre pôle */}
        <Select value={pole} onChange={setPole}>
          <option value="">Tous les pôles</option>
          {POLES.map((p) => (
            <option key={p} value={p}>{p}</option>
          ))}
        </Select>

        {/* Filtre programme */}
        <Select value={programme} onChange={setProgramme}>
          <option value="">Tous les programmes</option>
          {PROGRAMMES.map((tok) => (
            <option key={tok} value={tok}>{label(tok)}</option>
          ))}
        </Select>

        {/* Filtre étape */}
        <Select value={stage} onChange={setStage}>
          <option value="">Toutes les étapes</option>
          {STAGES.map((s) => (
            <option key={s.value} value={s.value}>{s.label}</option>
          ))}
        </Select>

        {hasFilters && (
          <button
            type="button"
            onClick={resetFilters}
            className="text-xs px-2.5 py-1.5 rounded-lg border transition-colors"
            style={{ borderColor: "var(--db-border)", color: "var(--db-text-muted)" }}
          >
            Réinitialiser
          </button>
        )}

        {/* Export CSV */}
        <button
          type="button"
          onClick={() => exportCsv(leads)}
          disabled={!leads.length}
          className="ml-auto flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-lg border transition-colors disabled:opacity-40"
          style={{ borderColor: "var(--db-accent)", color: "var(--db-accent)" }}
        >
          <Download size={13} />
          Export CSV
        </button>
      </div>

      {/* ── Tableau ──────────────────────────────────────────────── */}
      <div
        className="db-card rounded-xl border overflow-hidden"
        style={{ background: "var(--db-surface)", borderColor: "var(--db-border)" }}
      >
        <div className="flex items-center justify-between px-4 py-3" style={{ borderBottom: "1px solid var(--db-border)" }}>
          <p className="text-[13px] font-semibold" style={{ color: "var(--db-text)" }}>
            Leads {demo && <span style={{ color: "var(--db-accent)" }}>(démo)</span>}
            <span style={{ color: "var(--db-text-hint)" }}> · {leads.length}</span>
          </p>
          {loading && <RefreshCw size={13} className="animate-spin" style={{ color: "var(--db-text-hint)" }} />}
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left min-w-[920px]">
            <thead>
              <tr style={{ borderBottom: "1px solid var(--db-border)" }}>
                {["Nom complet", "Téléphone", "Email", "Programme", "Pôle", "Ville", "Date", "Étape", "Action"].map((h) => (
                  <th key={h} className={TH} style={{ color: "var(--db-text-hint)" }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {loading ? (
                Array.from({ length: 5 }).map((_, i) => (
                  <tr key={i}>
                    {Array.from({ length: 9 }).map((_, j) => (
                      <td key={j} className="px-3 py-3">
                        <div className="db-skeleton h-3 rounded" style={{ width: 70 }} />
                      </td>
                    ))}
                  </tr>
                ))
              ) : leads.length === 0 ? (
                <tr>
                  <td colSpan={9} className="py-12 text-center">
                    <p className="text-3xl mb-2">🔍</p>
                    <p className="text-sm font-medium" style={{ color: "var(--db-text-muted)" }}>
                      Aucun lead pour ces filtres
                    </p>
                  </td>
                </tr>
              ) : (
                leads.map((l, i) => {
                  const key = l.id ?? `${l.nom}-${i}`;
                  const busy = busyId === (l.id ?? l.nom);
                  return (
                    <tr
                      key={key}
                      className="transition-colors"
                      style={{ borderBottom: "1px solid var(--db-border)", opacity: busy ? 0.5 : 1 }}
                      onMouseEnter={(e) => (e.currentTarget.style.background = "var(--db-surface-hover)")}
                      onMouseLeave={(e) => (e.currentTarget.style.background = "transparent")}
                    >
                      <td className="px-3 py-2.5 font-medium text-[13px]" style={{ color: "var(--db-text)" }}>
                        {l.nom || "—"}
                      </td>
                      <td className="px-3 py-2.5 text-[12px] tabular-nums" style={{ color: "var(--db-text-muted)" }}>
                        {l.telephone || "—"}
                      </td>
                      <td className="px-3 py-2.5 text-[12px]" style={{ color: "var(--db-text-muted)" }}>
                        {l.email || "—"}
                      </td>
                      <td className="px-3 py-2.5 text-[12px]" style={{ color: "var(--db-text)" }}>
                        {l.programme || "—"}
                      </td>
                      <td className="px-3 py-2.5 text-[12px]" style={{ color: "var(--db-text-muted)" }}>
                        {l.pole || "—"}
                      </td>
                      <td className="px-3 py-2.5 text-[12px]" style={{ color: "var(--db-text-hint)" }}>
                        {l.ville || "—"}
                      </td>
                      <td className="px-3 py-2.5 text-[11px] tabular-nums" style={{ color: "var(--db-text-hint)" }}>
                        {l.date || "—"}
                      </td>
                      <td className="px-3 py-2.5">
                        <StageBadge statut={l.statut} />
                      </td>
                      <td className="px-3 py-2.5">
                        <Select
                          value={canonStage(l.statut)}
                          onChange={(v) => onStageChange(l, v)}
                          className="!py-1 text-[11px]"
                          title="Changer l’étape → envoie automatiquement la notification correspondante"
                        >
                          {STAGES.map((s) => (
                            <option key={s.value} value={s.value}>{s.label}</option>
                          ))}
                        </Select>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
