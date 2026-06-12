// Aire « Tendance des leads par mois » (contexte historique).
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { ACCENT } from "../../utils/programmes";
import { Tile } from "./Tile";

function MonthlyTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div
      style={{
        background: "#0f1117",
        border: "1px solid #2a2f3e",
        borderRadius: 8,
        padding: "8px 12px",
        fontSize: 12,
      }}
    >
      <p style={{ color: "#94a3b8", marginBottom: 4, fontSize: 11 }}>{label}</p>
      <p style={{ color: "#F39C12", fontWeight: 700 }}>{payload[0].value} leads</p>
    </div>
  );
}

/**
 * @param {{data: {mois: string, leads: number}[]}} props
 */
export function MonthlyArea({ data }) {
  return (
    <Tile title="Tendance mensuelle" className="flex-1 min-h-[240px]">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 4, right: 12, left: -18, bottom: 4 }}>
          <defs>
            <linearGradient id="grad-mois" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={ACCENT} stopOpacity={0.35} />
              <stop offset="100%" stopColor={ACCENT} stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#2a2f3e" vertical={false} />
          <XAxis
            dataKey="mois"
            tick={{ fontSize: 10, fill: "#64748b" }}
            axisLine={false}
            tickLine={false}
          />
          <YAxis
            allowDecimals={false}
            tick={{ fontSize: 11, fill: "#64748b" }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip content={<MonthlyTooltip />} />
          <Area
            type="monotone"
            dataKey="leads"
            stroke={ACCENT}
            strokeWidth={2.5}
            fill="url(#grad-mois)"
            dot={{ r: 3, fill: ACCENT }}
          />
        </AreaChart>
      </ResponsiveContainer>
    </Tile>
  );
}
