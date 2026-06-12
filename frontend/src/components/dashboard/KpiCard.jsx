/**
 * KPI card for the dark analytics dashboard.
 *
 * Props
 *   icon      – Lucide component (e.g. Users)
 *   label     – muted text above value
 *   value     – large displayed metric
 *   trend     – number (±%) or null
 *   trendUp   – bool override for arrow direction
 *   accent    – true → left orange border + icon tint
 *   isLoading – skeleton mode
 */
export function KpiCard({
  icon: Icon,
  label,
  value,
  trend = null,
  trendUp = null,
  accent = false,
  isLoading = false,
}) {
  if (isLoading) {
    return (
      <div
        className="rounded-xl p-4 border"
        style={{
          background: "var(--db-surface)",
          borderColor: "var(--db-border)",
          minHeight: 100,
        }}
      >
        <div className="db-skeleton h-2.5 w-24 rounded mb-4" />
        <div className="db-skeleton h-6 w-16 rounded mb-2" />
        <div className="db-skeleton h-2 w-12 rounded" />
      </div>
    );
  }

  const isUp =
    trendUp !== null ? trendUp : typeof trend === "number" && trend > 0;
  const hasTrend = trend !== null && trend !== undefined;

  return (
    <div
      className="db-card rounded-xl p-4 border flex flex-col gap-2"
      style={{
        background: "var(--db-surface)",
        borderColor: "var(--db-border)",
        borderLeftColor: accent ? "var(--db-accent)" : "var(--db-border)",
        borderLeftWidth: accent ? "2px" : "1px",
      }}
    >
      {/* Top row: icon + trend badge */}
      <div className="flex items-center justify-between">
        {Icon ? (
          <span
            className="flex items-center justify-center w-7 h-7 rounded-lg"
            style={{ background: "var(--db-surface-hover)" }}
          >
            <Icon
              size={14}
              style={{ color: accent ? "var(--db-accent)" : "var(--db-accent-blue)" }}
            />
          </span>
        ) : (
          <span />
        )}

        {hasTrend && (
          <span
            className="text-[10px] font-bold px-1.5 py-0.5 rounded-md"
            style={{
              background: isUp
                ? "rgba(74,222,128,0.12)"
                : "rgba(248,113,113,0.12)",
              color: isUp ? "var(--db-success)" : "var(--db-danger)",
            }}
          >
            {isUp ? "↑" : "↓"} {Math.abs(Number(trend))}%
          </span>
        )}
      </div>

      {/* Label */}
      <p
        className="text-[11px] font-medium uppercase tracking-wide leading-none"
        style={{ color: "var(--db-text-muted)" }}
      >
        {label}
      </p>

      {/* Value */}
      <p
        className="text-[22px] font-extrabold leading-none"
        style={{ color: "var(--db-text)" }}
      >
        {value ?? "—"}
      </p>
    </div>
  );
}
