// Panneau d'alertes (styles rouge / orange / vert) du tableau de bord.
import { Tile } from "./Tile";

const ALERT_STYLE = {
  rouge: { bg: "#FDECEC", border: "#E5484D", text: "#B42318", icon: "🔴" },
  orange: { bg: "#FFF4E5", border: "#E8611A", text: "#B45309", icon: "🟠" },
  vert: { bg: "#E6F7F0", border: "#00C896", text: "#067647", icon: "🟢" },
};

/**
 * @param {{alertes: {niveau: "rouge"|"orange"|"vert", message: string}[]}} props
 */
export function AlertsPanel({ alertes }) {
  return (
    <Tile title="Alertes" className="h-full" bodyClass="space-y-2">
      {(alertes || []).length === 0 ? (
        <p className="text-xs text-muted-2">Aucune alerte.</p>
      ) : (
        alertes.map((a, i) => {
          const s = ALERT_STYLE[a.niveau] || ALERT_STYLE.vert;
          return (
            <div
              key={i}
              className="flex items-center gap-2.5 rounded-lg border px-3 py-2.5 text-sm"
              style={{ background: s.bg, borderColor: s.border, color: s.text }}
            >
              <span aria-hidden="true">{s.icon}</span>
              <span className="font-medium">{a.message}</span>
            </div>
          );
        })
      )}
    </Tile>
  );
}
