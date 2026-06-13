import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";

/** Colour per pôle — handles both old ("B2B/B2C","Twiza") and new labels. */
const POLE_COLOR = {
  "B2G":     "#1D9E75",
  "B2B/B2C": "#378ADD",
  "B2B":     "#378ADD",
  "Twiza":   "#F39C12",
  "B2C":     "#F39C12",
};

function DarkTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const { name, value } = payload[0];
  return (
    <div
      style={{
        background: "var(--db-surface)",
        border: "1px solid var(--db-border)",
        borderRadius: 8,
        padding: "8px 12px",
        fontSize: 12,
      }}
    >
      <p style={{ color: "var(--db-text-muted)", fontSize: 11, marginBottom: 2 }}>{name}</p>
      <p style={{ color: "var(--db-text)", fontWeight: 700 }}>{value} leads</p>
    </div>
  );
}

/**
 * Donut chart — répartition par pôle.
 *
 * Props
 *   data  – [{name: "B2G"|"B2B/B2C"|"Twiza", value: number}]
 *   title – optional label
 */
export function DashboardDonutChart({ data = [], title = "Répartition pôles" }) {
  const total = data.reduce((s, d) => s + (d.value || 0), 0);

  return (
    <div
      className="db-card rounded-xl border p-4 h-full flex flex-col"
      style={{ background: "var(--db-surface)", borderColor: "var(--db-border)" }}
    >
      <p
        className="text-[11px] font-semibold uppercase tracking-widest mb-2"
        style={{ color: "var(--db-text-muted)" }}
      >
        {title}
      </p>

      {/* Chart + centre label */}
      <div className="relative flex-1 min-h-[180px]">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              dataKey="value"
              nameKey="name"
              cx="50%"
              cy="50%"
              innerRadius="56%"
              outerRadius="80%"
              paddingAngle={3}
              stroke="none"
              isAnimationActive
              animationDuration={700}
            >
              {data.map((entry) => (
                <Cell
                  key={entry.name}
                  fill={POLE_COLOR[entry.name] ?? "#F39C12"}
                />
              ))}
            </Pie>
            <Tooltip content={<DarkTooltip />} />
          </PieChart>
        </ResponsiveContainer>

        {/* Centre */}
        <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
          <span
            className="text-2xl font-extrabold leading-none"
            style={{ color: "var(--db-text)" }}
          >
            {total}
          </span>
          <span className="text-[10px] mt-0.5" style={{ color: "var(--db-text-hint)" }}>
            leads
          </span>
        </div>
      </div>

      {/* Legend */}
      <div className="mt-3 space-y-2">
        {data.map((entry) => {
          const pct = total ? Math.round((entry.value / total) * 100) : 0;
          const col = POLE_COLOR[entry.name] ?? "#F39C12";
          return (
            <div key={entry.name} className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span
                  style={{
                    width: 8,
                    height: 8,
                    borderRadius: 2,
                    background: col,
                    flexShrink: 0,
                    display: "inline-block",
                  }}
                />
                <span className="text-[12px]" style={{ color: "var(--db-text-muted)" }}>
                  {entry.name}
                </span>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-[11px]" style={{ color: "var(--db-text-hint)" }}>
                  {entry.value}
                </span>
                <span
                  className="text-[11px] font-bold w-9 text-right"
                  style={{ color: col }}
                >
                  {pct}%
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
