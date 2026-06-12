import { useEffect, useState } from "react";

const LANG_ROWS = [
  { id: "fr",     label: "Français", color: "var(--db-accent-blue)" },
  { id: "ar",     label: "Arabe",    color: "var(--db-accent)"      },
  { id: "darija", label: "Darija",   color: "var(--db-accent-green)" },
];

/**
 * Language distribution bars + avg messages card.
 *
 * Props
 *   sessions    – { fr: number, ar: number, darija: number }
 *   avgMessages – number
 *   isLoading   – bool
 */
export function LanguageStats({
  sessions = { fr: 0, ar: 0, darija: 0 },
  avgMessages = 0,
  isLoading = false,
}) {
  const [animated, setAnimated] = useState(false);
  useEffect(() => {
    if (isLoading) return;
    const t = setTimeout(() => setAnimated(true), 80);
    return () => clearTimeout(t);
  }, [isLoading]);

  const total = Object.values(sessions).reduce((s, v) => s + (v || 0), 0);

  if (isLoading) {
    return (
      <div
        className="rounded-xl border p-4"
        style={{ background: "var(--db-surface)", borderColor: "var(--db-border)" }}
      >
        <div className="db-skeleton h-2.5 w-28 rounded mb-4" />
        {[0, 1, 2].map((i) => (
          <div key={i} className="mb-3">
            <div className="db-skeleton h-2 w-20 rounded mb-1.5" />
            <div className="db-skeleton h-1.5 rounded-full" />
          </div>
        ))}
      </div>
    );
  }

  return (
    <div
      className="db-card rounded-xl border p-4"
      style={{ background: "var(--db-surface)", borderColor: "var(--db-border)" }}
    >
      <p
        className="text-[11px] font-semibold uppercase tracking-widest mb-4"
        style={{ color: "var(--db-text-muted)" }}
      >
        Langues — Chatbot ESTIA
      </p>

      <div className="space-y-3">
        {LANG_ROWS.map(({ id, label, color }) => {
          const count = sessions[id] || 0;
          const pct = total ? Math.round((count / total) * 100) : 0;
          return (
            <div key={id}>
              <div className="flex items-center justify-between mb-1">
                <span className="text-[12px]" style={{ color: "var(--db-text-muted)" }}>
                  {label}
                </span>
                <span
                  className="text-[11px] font-semibold"
                  style={{ color: "var(--db-text)" }}
                >
                  {count}
                  <span className="font-normal ml-1" style={{ color: "var(--db-text-hint)" }}>
                    ({pct}%)
                  </span>
                </span>
              </div>
              <div
                className="h-1.5 rounded-full overflow-hidden"
                style={{ background: "var(--db-surface-hover)" }}
              >
                <div
                  className="h-full rounded-full db-bar-animated"
                  style={{
                    width: animated ? `${pct}%` : "0%",
                    background: color,
                  }}
                />
              </div>
            </div>
          );
        })}
      </div>

      {/* Avg messages metric */}
      <div
        className="mt-4 pt-3 border-t flex items-center justify-between"
        style={{ borderColor: "var(--db-border)" }}
      >
        <p className="text-[11px] uppercase tracking-wide" style={{ color: "var(--db-text-hint)" }}>
          Avg messages / session
        </p>
        <p
          className="text-xl font-extrabold"
          style={{ color: "var(--db-accent)" }}
        >
          {Number(avgMessages).toFixed(1)}
        </p>
      </div>
    </div>
  );
}
