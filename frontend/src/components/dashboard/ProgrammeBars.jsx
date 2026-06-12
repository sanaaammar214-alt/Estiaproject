// Barres « Leads par programme », triées décroissantes, avec cross-filtering :
// cliquer une barre applique le filtre programme (re-clic = désélection).
// Quand un pôle est sélectionné, seuls ses programmes restent affichés.
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { ACCENT } from "../../utils/programmes";
import { Tile } from "./Tile";

/**
 * @param {{data: {token: string, programme: string, leads: number}[],
 *   selected: string|null, onSelect: (token: string|null) => void}} props
 */
export function ProgrammeBars({ data, selected, onSelect }) {
  return (
    <Tile title="Leads par programme" className="h-full">
      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={data} margin={{ top: 4, right: 8, left: -18, bottom: 36 }}>
          <XAxis
            dataKey="programme"
            angle={-35}
            textAnchor="end"
            height={56}
            tick={{ fontSize: 11, fill: "#555" }}
            interval={0}
          />
          <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#999" }} />
          <Tooltip
            cursor={{ fill: "rgba(232,97,26,0.06)" }}
            formatter={(v) => [`${v} leads`, "Leads"]}
          />
          <Bar
            dataKey="leads"
            radius={[4, 4, 0, 0]}
            onClick={(d) => onSelect(d?.token === selected ? null : d?.token)}
          >
            {data.map((entry) => {
              const dim = selected && selected !== entry.token;
              return (
                <Cell
                  key={entry.token}
                  fill={ACCENT}
                  fillOpacity={dim ? 0.28 : 1}
                  className="cursor-pointer outline-none"
                />
              );
            })}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </Tile>
  );
}
