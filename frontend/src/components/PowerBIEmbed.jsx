import { useState } from "react";

const POWERBI_URL = import.meta.env.VITE_POWERBI_EMBED_URL || "";

export default function PowerBIEmbed() {
  const [loading, setLoading] = useState(true);

  if (!POWERBI_URL) {
    return (
      <div style={{
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        height: "400px",
        background: "var(--db-surface)",
        borderRadius: "12px",
        border: "0.5px solid var(--db-border)",
        gap: "12px"
      }}>
        <span style={{ fontSize: "32px" }}>📊</span>
        <p style={{ color: "var(--db-text-muted)", fontSize: "14px", margin: 0 }}>
          Dashboard Power BI non configuré
        </p>
        <p style={{ color: "var(--db-text-hint)", fontSize: "12px", margin: 0 }}>
          Ajoutez VITE_POWERBI_EMBED_URL dans votre fichier .env
        </p>
      </div>
    );
  }

  return (
    <div style={{ position: "relative", width: "100%", height: "680px" }}>
      {loading && (
        <div style={{
          position: "absolute",
          inset: 0,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          background: "var(--db-surface)",
          borderRadius: "12px",
          border: "0.5px solid var(--db-border)"
        }}>
          <p style={{ color: "var(--db-text-muted)", fontSize: "14px" }}>
            Chargement du dashboard...
          </p>
        </div>
      )}
      <iframe
        src={POWERBI_URL}
        width="100%"
        height="680px"
        frameBorder="0"
        allowFullScreen
        title="Dashboard Power BI Station A"
        onLoad={() => setLoading(false)}
        style={{
          borderRadius: "12px",
          border: "0.5px solid var(--db-border)",
          display: loading ? "none" : "block"
        }}
      />
    </div>
  );
}
