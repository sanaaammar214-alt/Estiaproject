// Tableau des leads : avatars initiales, badges statut, pagination.
import { useMemo, useState } from "react";
import { Search } from "lucide-react";
import { Tile } from "./Tile";

const PAR_PAGE = 10;

/** Initiales à partir d'un nom (max 2 lettres). */
function initials(name = "") {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((w) => w[0]?.toUpperCase() ?? "")
    .join("");
}

/** Couleur de l'avatar dérivée du nom (déterministe). */
const AVATAR_COLORS = [
  "#F39C12", "#378ADD", "#1D9E75", "#7F77DD",
  "#f87171", "#4ade80", "#fb923c", "#a78bfa",
];
function avatarColor(name = "") {
  let h = 0;
  for (let i = 0; i < name.length; i++) h = (h * 31 + name.charCodeAt(i)) >>> 0;
  return AVATAR_COLORS[h % AVATAR_COLORS.length];
}

/** Badge coloré selon le statut CRM. */
const STATUT_STYLES = {
  "Nouveau lead":         { bg: "rgba(100,116,139,0.12)", color: "#555555"  },
  "Qualifié par ESTIA":  { bg: "rgba(29,158,117,0.18)",  color: "#1D9E75"  },
  "En cours de traitement": { bg: "rgba(243,156,18,0.18)", color: "#F39C12" },
  "Inscrit au programme": { bg: "rgba(55,138,221,0.18)", color: "#378ADD"  },
  "Converti":             { bg: "rgba(22,163,74,0.12)",  color: "#16a34a"  },
  // short labels (from mock / alternate API spellings)
  "Nouveau":              { bg: "rgba(100,116,139,0.12)", color: "#555555"  },
  "Qualifié":             { bg: "rgba(29,158,117,0.18)",  color: "#1D9E75"  },
  "En cours":             { bg: "rgba(243,156,18,0.18)",  color: "#F39C12"  },
  "Gagné":                { bg: "rgba(22,163,74,0.12)",   color: "#16a34a"  },
  "Perdu":                { bg: "rgba(248,113,113,0.18)", color: "#f87171"  },
};

function StatutBadge({ statut }) {
  const style =
    STATUT_STYLES[statut] ?? { bg: "rgba(100,116,139,0.18)", color: "#94a3b8" };
  return (
    <span
      className="px-2 py-0.5 rounded-full text-[10px] font-semibold whitespace-nowrap"
      style={{ background: style.bg, color: style.color }}
    >
      {statut}
    </span>
  );
}

/** 3 skeleton rows while loading. */
function SkeletonRows() {
  return Array.from({ length: 3 }).map((_, i) => (
    <tr key={i}>
      {Array.from({ length: 6 }).map((_, j) => (
        <td key={j} className="px-3 py-3">
          <div className="db-skeleton h-3 rounded" style={{ width: j === 0 ? 32 : j === 1 ? 88 : 60 }} />
        </td>
      ))}
    </tr>
  ));
}

/** Empty state. */
function EmptyState({ filtered }) {
  return (
    <tr>
      <td colSpan={6} className="py-12 text-center">
        <p className="text-3xl mb-2">🔍</p>
        <p className="text-sm font-medium" style={{ color: "var(--db-text-muted)" }}>
          {filtered ? "Aucun résultat pour cette recherche" : "Aucune donnée disponible"}
        </p>
        <p className="text-xs mt-1" style={{ color: "var(--db-text-hint)" }}>
          Vérifiez la connexion Odoo ou rechargez.
        </p>
      </td>
    </tr>
  );
}

/**
 * @param {{ leads: array, loading?: boolean }} props
 * leads items: { nom, programme, pole, ville?, date, statut }
 */
export function LeadsTable({ leads = [], loading = false }) {
  const [recherche, setRecherche] = useState("");
  const [page, setPage]           = useState(0);

  const filtered = useMemo(() => {
    const q = recherche.trim().toLowerCase();
    if (!q) return leads;
    return leads.filter(
      (l) =>
        (l.nom || "").toLowerCase().includes(q) ||
        (l.programme || "").toLowerCase().includes(q)
    );
  }, [leads, recherche]);

  const pages   = Math.max(1, Math.ceil(filtered.length / PAR_PAGE));
  const pageIdx = Math.min(page, pages - 1);
  const visible = filtered.slice(pageIdx * PAR_PAGE, pageIdx * PAR_PAGE + PAR_PAGE);

  const searchInput = (
    <div className="relative">
      <Search
        size={12}
        className="absolute left-2.5 top-1/2 -translate-y-1/2 pointer-events-none"
        style={{ color: "var(--db-text-hint)" }}
      />
      <input
        type="search"
        value={recherche}
        onChange={(e) => { setRecherche(e.target.value); setPage(0); }}
        placeholder="Nom, programme…"
        className="pl-7 pr-3 py-1.5 rounded-lg border text-xs focus:outline-none w-36"
        style={{
          background:   "var(--db-surface-hover)",
          borderColor:  "var(--db-border)",
          color:        "var(--db-text)",
        }}
      />
    </div>
  );

  return (
    <Tile
      title={`Leads récents (${filtered.length})`}
      action={searchInput}
      bodyClass="flex flex-col"
      className="h-full"
    >
      {/* Table wrapper — horizontal scroll on mobile */}
      <div className="overflow-x-auto -mx-1">
        <table className="w-full text-left text-sm min-w-[520px]">
          <thead>
            <tr style={{ borderBottom: "1px solid var(--db-border)" }}>
              {["", "Nom", "Programme", "Ville", "Date", "Statut"].map((h) => (
                <th
                  key={h}
                  className="px-3 py-2 text-[10px] font-semibold uppercase tracking-widest"
                  style={{ color: "var(--db-text-hint)" }}
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <SkeletonRows />
            ) : visible.length === 0 ? (
              <EmptyState filtered={recherche.trim().length > 0} />
            ) : (
              visible.map((l, i) => {
                const nom = l.partner_name || l.nom || "—";
                const bg  = avatarColor(nom);
                return (
                  <tr
                    key={`${nom}-${i}`}
                    className="transition-colors"
                    style={{ borderBottom: "1px solid var(--db-border)" }}
                    onMouseEnter={(e) =>
                      (e.currentTarget.style.background = "var(--db-surface-hover)")
                    }
                    onMouseLeave={(e) =>
                      (e.currentTarget.style.background = "transparent")
                    }
                  >
                    {/* Avatar */}
                    <td className="px-3 py-2.5">
                      <span
                        className="flex items-center justify-center w-7 h-7 rounded-full text-[10px] font-bold flex-shrink-0"
                        style={{ background: bg, color: "#fff" }}
                      >
                        {initials(nom)}
                      </span>
                    </td>
                    <td
                      className="px-3 py-2.5 font-medium text-[13px]"
                      style={{ color: "var(--db-text)" }}
                    >
                      {nom}
                    </td>
                    <td
                      className="px-3 py-2.5 text-[12px]"
                      style={{ color: "var(--db-text-muted)" }}
                    >
                      {l.programme || "—"}
                    </td>
                    <td
                      className="px-3 py-2.5 text-[12px]"
                      style={{ color: "var(--db-text-hint)" }}
                    >
                      {l.ville || l.city || "—"}
                    </td>
                    <td
                      className="px-3 py-2.5 text-[11px] tabular-nums"
                      style={{ color: "var(--db-text-hint)" }}
                    >
                      {l.date || "—"}
                    </td>
                    <td className="px-3 py-2.5">
                      <StatutBadge statut={l.statut || "—"} />
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {pages > 1 && (
        <div
          className="mt-auto flex items-center justify-between pt-3 text-xs"
          style={{ color: "var(--db-text-muted)" }}
        >
          <button
            type="button"
            onClick={() => setPage((p) => Math.max(0, p - 1))}
            disabled={pageIdx === 0}
            className="rounded-lg border px-2.5 py-1 transition-colors disabled:opacity-40"
            style={{ borderColor: "var(--db-border)" }}
          >
            ← Précédent
          </button>
          <span style={{ color: "var(--db-text-hint)" }}>
            {pageIdx + 1} / {pages}
          </span>
          <button
            type="button"
            onClick={() => setPage((p) => Math.min(pages - 1, p + 1))}
            disabled={pageIdx >= pages - 1}
            className="rounded-lg border px-2.5 py-1 transition-colors disabled:opacity-40"
            style={{ borderColor: "var(--db-border)" }}
          >
            Suivant →
          </button>
        </div>
      )}
    </Tile>
  );
}
