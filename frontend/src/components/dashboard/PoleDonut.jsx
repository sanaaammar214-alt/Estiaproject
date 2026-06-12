// Donut « Répartition par pôle » avec cross-filtering :
// cliquer une part applique le filtre pôle (re-clic = désélection) ; les parts
// non sélectionnées passent en opacité réduite (effet Power BI).
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { POLE_COLORS, POLES } from "../../utils/programmes";
import { Tile } from "./Tile";

/**
 * @param {{data: {name: string, value: number}[], selected: string|null,
 *   onSelect: (pole: string|null) => void}} props
 *   data[i].name doit correspondre à un pôle de POLES (« B2G », « B2B/B2C », « Twiza »).
 */
export function PoleDonut({ data, selected, onSelect }) {
  const total = data.reduce((acc, d) => acc + (d.value || 0), 0);

  return (
    <Tile title="Répartition par pôle" className="h-full">
      <div className="relative">
        <ResponsiveContainer width="100%" height={220}>
          <PieChart>
            <Pie
              data={data}
              dataKey="value"
              nameKey="name"
              cx="50%"
              cy="50%"
              innerRadius={58}
              outerRadius={84}
              paddingAngle={2}
              stroke="none"
              onClick={(d) => onSelect(d?.name === selected ? null : d?.name)}
            >
              {data.map((entry) => {
                const i = POLES.indexOf(entry.name);
                const dim = selected && selected !== entry.name;
                return (
                  <Cell
                    key={entry.name}
                    fill={POLE_COLORS[i] || POLE_COLORS[0]}
                    fillOpacity={dim ? 0.28 : 1}
                    className="cursor-pointer outline-none"
                  />
                );
              })}
            </Pie>
            <Tooltip formatter={(v, n) => [`${v} leads`, n]} />
          </PieChart>
        </ResponsiveContainer>

        {/* Valeur centrale */}
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-2xl font-extrabold text-text">{total}</span>
          <span className="text-[11px] uppercase tracking-wide text-muted-2">
            {selected || "Total"}
          </span>
        </div>
      </div>

      {/* Légende cliquable */}
      <div className="mt-2 flex flex-wrap justify-center gap-3">
        {data.map((entry) => {
          const i = POLES.indexOf(entry.name);
          const dim = selected && selected !== entry.name;
          return (
            <button
              key={entry.name}
              type="button"
              onClick={() => onSelect(entry.name === selected ? null : entry.name)}
              className={`flex items-center gap-1.5 text-xs transition-opacity motion-reduce:transition-none ${
                dim ? "opacity-40" : "opacity-100"
              }`}
            >
              <span
                className="h-2.5 w-2.5 rounded-sm"
                style={{ background: POLE_COLORS[i] || POLE_COLORS[0] }}
              />
              <span className="text-muted">{entry.name}</span>
            </button>
          );
        })}
      </div>
    </Tile>
  );
}
