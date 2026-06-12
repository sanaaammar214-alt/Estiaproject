// Ligne hebdomadaire (8 dernières semaines) + ReferenceLine pointillée à la
// prévision de la semaine prochaine (libellée « Prévision »).
import {
  CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { ACCENT, BLUE } from "../../utils/programmes";
import { Tile } from "./Tile";

/**
 * @param {{data: {semaine: string, count: number}[], prevision: number}} props
 */
export function WeeklyForecast({ data, prevision }) {
  return (
    <Tile title="Leads par semaine (prévision S+1)" className="h-full">
      <ResponsiveContainer width="100%" height={260}>
        <LineChart data={data} margin={{ top: 8, right: 16, left: -18, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#eee" vertical={false} />
          <XAxis dataKey="semaine" tick={{ fontSize: 11, fill: "#999" }} />
          <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#999" }} />
          <Tooltip formatter={(v) => [`${v} leads`, "Leads"]} />
          <ReferenceLine
            y={prevision}
            stroke={BLUE}
            strokeDasharray="5 4"
            strokeWidth={1.5}
            label={{ value: `Prévision ${prevision}`, position: "insideTopRight", fontSize: 11, fill: BLUE }}
          />
          <Line
            type="monotone"
            dataKey="count"
            stroke={ACCENT}
            strokeWidth={2.5}
            dot={{ r: 3, fill: ACCENT }}
            activeDot={{ r: 5 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </Tile>
  );
}
