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
        background: "#161b27",
        borderRadius: "12px",
        border: "0.5px solid #2a2f3e",
        gap: "12px"
      }}>
        <span style={{ fontSize: "32px" }}>📊</span>
        <p style={{ color: "#94a3b8", fontSize: "14px", margin: 0 }}>
          Dashboard Power BI non configuré
        </p>
        <p style={{ color: "#64748b", fontSize: "12px", margin: 0 }}>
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
          background: "#161b27",
          borderRadius: "12px",
          border: "0.5px solid #2a2f3e"
        }}>
          <p style={{ color: "#94a3b8", fontSize: "14px" }}>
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
          border: "0.5px solid #2a2f3e",
          display: loading ? "none" : "block"
        }}
      />
    </div>
  );
}
