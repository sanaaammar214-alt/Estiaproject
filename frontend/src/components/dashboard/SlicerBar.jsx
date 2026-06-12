// Bandeau de slicers horizontal (style Power BI) : Pôle, Programme, Période.
// Le filtre est remonté à la page via onChange ; « Effacer » réinitialise tout.
import { PERIODES, POLES, PROGRAMMES, label } from "../../utils/programmes";

const SELECT_STYLE = {
  background: "var(--db-surface-hover)",
  borderColor: "var(--db-border)",
  color:       "var(--db-text)",
};

/**
 * @param {{filters: {pole: string|null, programme: string|null, periode: string},
 *   onChange: (patch: object) => void, onClear: () => void}} props
 */
export function SlicerBar({ filters, onChange, onClear }) {
  const actif = filters.pole || filters.programme || filters.periode !== "tout";

  return (
    <div
      className="flex flex-wrap items-end gap-3 rounded-lg border p-3"
      style={{ background: "var(--db-surface)", borderColor: "var(--db-border)" }}
    >
      <span
        className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide"
        style={{ color: "var(--db-text-hint)" }}
      >
        <FilterIcon /> Filtres
      </span>

      {/* Pôle */}
      <label className="flex flex-col gap-1">
        <span
          className="text-[11px] font-medium uppercase"
          style={{ color: "var(--db-text-hint)" }}
        >
          Pôle
        </span>
        <select
          className="rounded-lg border px-3 py-2 text-sm focus:outline-none"
          style={SELECT_STYLE}
          value={filters.pole || ""}
          onChange={(e) => onChange({ pole: e.target.value || null })}
        >
          <option value="">Tous</option>
          {POLES.map((p) => (
            <option key={p} value={p}>{p}</option>
          ))}
        </select>
      </label>

      {/* Programme */}
      <label className="flex flex-col gap-1">
        <span
          className="text-[11px] font-medium uppercase"
          style={{ color: "var(--db-text-hint)" }}
        >
          Programme
        </span>
        <select
          className="rounded-lg border px-3 py-2 text-sm focus:outline-none"
          style={SELECT_STYLE}
          value={filters.programme || ""}
          onChange={(e) => onChange({ programme: e.target.value || null })}
        >
          <option value="">Tous</option>
          {PROGRAMMES.map((p) => (
            <option key={p} value={p}>{label(p)}</option>
          ))}
        </select>
      </label>

      {/* Période — segmenté */}
      <div className="flex flex-col gap-1">
        <span
          className="text-[11px] font-medium uppercase"
          style={{ color: "var(--db-text-hint)" }}
        >
          Période
        </span>
        <div
          className="flex overflow-hidden rounded-lg border"
          style={{ borderColor: "var(--db-border)" }}
        >
          {PERIODES.map((p) => (
            <button
              key={p.id}
              type="button"
              onClick={() => onChange({ periode: p.id })}
              className="px-3 py-2 text-xs font-medium transition-colors motion-reduce:transition-none"
              style={{
                background: filters.periode === p.id ? "var(--db-accent)" : "var(--db-surface)",
                color:      filters.periode === p.id ? "#000"             : "var(--db-text-muted)",
              }}
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      {actif && (
        <button
          type="button"
          onClick={onClear}
          className="ml-auto self-center rounded-lg border px-3 py-2 text-xs font-medium transition-colors motion-reduce:transition-none"
          style={{ borderColor: "var(--db-border)", color: "var(--db-text-muted)" }}
          onMouseEnter={(e) => {
            e.currentTarget.style.borderColor = "var(--db-accent)";
            e.currentTarget.style.color       = "var(--db-accent)";
          }}
          onMouseLeave={(e) => {
            e.currentTarget.style.borderColor = "var(--db-border)";
            e.currentTarget.style.color       = "var(--db-text-muted)";
          }}
        >
          Effacer les filtres ✕
        </button>
      )}
    </div>
  );
}

function FilterIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3" />
    </svg>
  );
}
