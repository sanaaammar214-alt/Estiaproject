import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

/** One distinct colour per programme token. */
export const PROGRAMME_COLORS = {
  Fikra:            "#F39C12",
  CFYE:             "#378ADD",
  Tamwil:           "#1D9E75",
  Wajed:            "#7F77DD",
  INDH:             "#fb923c",
  INDH_Khemisset:   "#4ade80",
  Fundpreneur_INDH: "#f87171",
  Lalla_Home:       "#e879f9",
  CraftPreneur:     "#a78bfa",
  BoostJob:         "#34d399",
  Robotika:         "#60a5fa",
  Digipreneur:      "#f472b6",
};

function DarkTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const { programme, leads } = payload[0].payload;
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
      <p style={{ color: "var(--db-text-muted)", marginBottom: 4, fontSize: 11 }}>{programme}</p>
      <p style={{ color: "var(--db-accent)", fontWeight: 700 }}>{leads} leads</p>
    </div>
  );
}

/**
 * Horizontal bar chart — leads par programme.
 *
 * Props
 *   data     – [{token, programme, leads}]
 *   selected – active programme token (dims others)
 *   onSelect – (token|null) => void
 *   title    – optional override
 */
export function DashboardBarChart({
  data = [],
  selected = null,
  onSelect,
  title = "Leads par programme",
}) {
  return (
    <div
      className="db-card rounded-xl border p-4 h-full"
      style={{ background: "var(--db-surface)", borderColor: "var(--db-border)" }}
    >
      <p
        className="text-[11px] font-semibold uppercase tracking-widest mb-3"
        style={{ color: "var(--db-text-muted)" }}
      >
        {title}
      </p>

      <ResponsiveContainer width="100%" height={Math.max(220, data.length * 32 + 24)}>
        <BarChart
          data={data}
          layout="vertical"
          margin={{ top: 0, right: 20, left: 0, bottom: 0 }}
        >
          <CartesianGrid horizontal={false} stroke="#E8E8E8" strokeDasharray="3 3" />
          <XAxis
            type="number"
            allowDecimals={false}
            axisLine={false}
            tickLine={false}
            tick={{ fill: "#999999", fontSize: 11 }}
          />
          <YAxis
            type="category"
            dataKey="programme"
            width={116}
            axisLine={false}
            tickLine={false}
            tick={{ fill: "#555555", fontSize: 11 }}
          />
          <Tooltip
            content={<DarkTooltip />}
            cursor={{ fill: "rgba(0,0,0,0.04)" }}
          />
          <Bar
            dataKey="leads"
            radius={[0, 4, 4, 0]}
            isAnimationActive
            animationDuration={700}
            animationEasing="ease-out"
            onClick={(d) =>
              onSelect?.(d?.token === selected ? null : d?.token)
            }
          >
            {data.map((entry) => {
              const dim = selected && selected !== entry.token;
              return (
                <Cell
                  key={entry.token}
                  fill={PROGRAMME_COLORS[entry.token] ?? "#F39C12"}
                  fillOpacity={dim ? 0.25 : 1}
                  style={{ cursor: onSelect ? "pointer" : "default" }}
                />
              );
            })}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
