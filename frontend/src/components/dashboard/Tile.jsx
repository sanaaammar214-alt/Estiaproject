// Primitives de tuile « Power BI » (disposition dense) au thème Station A.
// Cartes compactes : coins arrondis, fine bordure, fond surface, titre discret.

/**
 * Tuile générique du tableau de bord.
 * @param {{title?: string, action?: React.ReactNode, className?: string,
 *   bodyClass?: string, children: React.ReactNode}} props
 */
export function Tile({ title, action, className = "", bodyClass = "", children }) {
  return (
    <section
      className={`flex flex-col rounded-lg border p-4 ${className}`}
      style={{ background: "var(--db-surface)", borderColor: "var(--db-border)" }}
    >
      {(title || action) && (
        <div className="mb-3 flex items-center justify-between gap-2">
          {title && (
            <h3
              className="text-xs font-semibold uppercase tracking-wide"
              style={{ color: "var(--db-text-hint)" }}
            >
              {title}
            </h3>
          )}
          {action}
        </div>
      )}
      <div className={`min-h-0 flex-1 ${bodyClass}`}>{children}</div>
    </section>
  );
}

/**
 * Tuile KPI : grande valeur + libellé + delta de tendance optionnel.
 * @param {{title: string, value: React.ReactNode, color?: string,
 *   trend?: {dir: "up"|"down"|"flat", pct: number}|null}} props
 */
export function KpiTile({ title, value, color = "#E8611A", trend = null }) {
  return (
    <Tile className="justify-between">
      <p className="text-xs font-semibold uppercase tracking-wide text-muted-2">{title}</p>
      <div className="mt-2 flex items-end justify-between gap-2">
        <p className="text-2xl font-extrabold leading-none sm:text-3xl" style={{ color }}>
          {value}
        </p>
        {trend && <TrendBadge dir={trend.dir} pct={trend.pct} />}
      </div>
    </Tile>
  );
}

/**
 * Indicateur de tendance coloré (↑ vert / ↓ rouge / → neutre).
 * @param {{dir: "up"|"down"|"flat", pct: number}} props
 */
export function TrendBadge({ dir, pct }) {
  const config = {
    up: { icon: "↑", cls: "bg-[#E6F7F0] text-[#067647]" },
    down: { icon: "↓", cls: "bg-[#FDECEC] text-[#B42318]" },
    flat: { icon: "→", cls: "bg-surface-2 text-muted" },
  };
  const c = config[dir] || config.flat;
  return (
    <span className={`flex items-center gap-0.5 rounded-md px-1.5 py-0.5 text-xs font-bold ${c.cls}`}>
      <span aria-hidden="true">{c.icon}</span>
      {Math.abs(pct)} %
    </span>
  );
}
