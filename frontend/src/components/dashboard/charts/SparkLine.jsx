import { Area, AreaChart, ResponsiveContainer } from "recharts";

/**
 * Minimal sparkline — no axes, no grid, just a smooth coloured area.
 *
 * Props
 *   data   – array of objects with a "value" key
 *   color  – hex stroke colour (default: #F39C12)
 *   height – px height (default: 48)
 */
export function SparkLine({ data = [], color = "#F39C12", height = 48 }) {
  const gradId = `spark-${color.replace("#", "")}`;

  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data} margin={{ top: 2, right: 0, left: 0, bottom: 2 }}>
        <defs>
          <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%"   stopColor={color} stopOpacity={0.35} />
            <stop offset="100%" stopColor={color} stopOpacity={0}    />
          </linearGradient>
        </defs>
        <Area
          type="monotone"
          dataKey="value"
          stroke={color}
          strokeWidth={2}
          fill={`url(#${gradId})`}
          dot={false}
          isAnimationActive
          animationDuration={1000}
          animationEasing="ease-out"
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
