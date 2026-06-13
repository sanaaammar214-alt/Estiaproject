/**
 * CampagnesTab — 3-section marketing campaign manager.
 *
 * Section 1 : Générateur IA (message generation with ESTIA)
 * Section 2 : Destinataires (3 tabs: Manuel / CSV / Odoo CRM)
 * Section 3 : Envoi + Historique (toggle démo/prod, progress, history)
 */
import { useState, useRef, useCallback } from "react";
import Papa from "papaparse";

import {
  generateMarketingMessage,
  sendCampaign,
  fetchDashboardLeads,
} from "../../utils/api";
import { PROGRAMMES, SEGMENTS, label } from "../../utils/programmes";
import AvatarSTIA from "../AvatarSTIA";

// ── Constants ─────────────────────────────────────────────────────────────────

const LANGUES = [
  { id: "fr",     label: "Français" },
  { id: "ar",     label: "Arabe"    },
  { id: "darija", label: "Darija"   },
];

const CANAUX_GEN  = ["WhatsApp", "Email", "SMS"];
const CANAUX_ENVOI = [
  { id: "whatsapp", label: "WhatsApp"  },
  { id: "email",    label: "Email"     },
  { id: "both",     label: "Les deux"  },
];

const CRM_STAGES = [
  "Tous", "Nouveau lead", "Qualifié par ESTIA",
  "En cours de traitement", "Inscrit au programme", "Converti",
];

// ── Style tokens (CSS var–based) ─────────────────────────────────────────────

const S = {
  card: {
    background: "var(--db-surface)",
    border: "1px solid var(--db-border)",
    borderRadius: 14,
    padding: 24,
  },
  input: {
    background: "var(--db-surface-hover)",
    border: "1px solid var(--db-border)",
    borderRadius: 8,
    padding: "8px 12px",
    color: "var(--db-text)",
    fontSize: 13,
    width: "100%",
    outline: "none",
    boxSizing: "border-box",
  },
  select: {
    background: "var(--db-surface-hover)",
    border: "1px solid var(--db-border)",
    borderRadius: 8,
    padding: "8px 12px",
    color: "var(--db-text)",
    fontSize: 13,
    width: "100%",
  },
  lbl: {
    fontSize: 11,
    fontWeight: 600,
    color: "var(--db-text-muted)",
    display: "block",
    marginBottom: 5,
    textTransform: "uppercase",
    letterSpacing: "0.05em",
  },
  sectionH: {
    fontSize: 14,
    fontWeight: 700,
    color: "var(--db-text)",
    margin: 0,
  },
  sectionSub: {
    fontSize: 12,
    color: "var(--db-text-hint)",
    margin: "4px 0 0",
  },
  th: {
    padding: "6px 12px",
    fontSize: 10,
    fontWeight: 700,
    color: "var(--db-text-hint)",
    textAlign: "left",
    textTransform: "uppercase",
    letterSpacing: "0.08em",
    whiteSpace: "nowrap",
  },
  td: {
    padding: "8px 12px",
    fontSize: 12,
    borderBottom: "1px solid var(--db-border)",
  },
};

// ── Small shared atoms ────────────────────────────────────────────────────────

function Btn({ children, onClick, disabled, variant = "primary", style: extra = {} }) {
  const base = {
    border: "none",
    borderRadius: 8,
    padding: "9px 20px",
    fontWeight: 700,
    fontSize: 13,
    cursor: disabled ? "not-allowed" : "pointer",
    transition: "opacity 0.15s",
    opacity: disabled ? 0.45 : 1,
    ...extra,
  };
  const colors = {
    primary:  { background: "var(--db-accent)", color: "#fff" },
    ghost:    { background: "transparent", border: "1px solid var(--db-border)", color: "var(--db-text-muted)" },
    green:    { background: "rgba(29,158,117,0.12)", border: "1px solid #1D9E75", color: "#1D9E75" },
    blue:     { background: "rgba(55,138,221,0.12)", border: "1px solid #378ADD", color: "#378ADD" },
    danger:   { background: "none", border: "none", color: "#f87171" },
  };
  return (
    <button type="button" onClick={onClick} disabled={disabled} style={{ ...base, ...colors[variant] }}>
      {children}
    </button>
  );
}

function StatusPill({ status }) {
  const MAP = {
    sent:     ["rgba(74,222,128,0.12)",   "#4ade80", "Envoyé"    ],
    skipped:  ["rgba(243,156,18,0.12)",   "#F39C12", "Ignoré"    ],
    failed:   ["rgba(248,113,113,0.12)",  "#f87171", "Échec"     ],
    disabled: ["rgba(100,116,139,0.12)",  "#64748b", "Désactivé" ],
  };
  const [bg, color, text] = MAP[status] ?? MAP.disabled;
  return (
    <span style={{ background: bg, color, fontSize: 11, fontWeight: 700, borderRadius: 20, padding: "2px 9px" }}>
      {text}
    </span>
  );
}

function SourcePill({ source }) {
  const MAP = {
    manuel: ["rgba(243,156,18,0.12)",   "#F39C12"],
    csv:    ["rgba(29,158,117,0.12)",   "#1D9E75"],
    odoo:   ["rgba(55,138,221,0.12)",   "#378ADD"],
  };
  const [bg, color] = MAP[source] ?? MAP.manuel;
  return (
    <span style={{ background: bg, color, fontSize: 10, fontWeight: 700, borderRadius: 20, padding: "2px 8px" }}>
      {source}
    </span>
  );
}

// ═══════════════════════════════════════════════════════════════════════════════
// SECTION 1 — AI Generator
// ═══════════════════════════════════════════════════════════════════════════════

function SectionGenerator({ onGenerated }) {
  const [segment,    setSegment]    = useState(SEGMENTS[0]);
  const [programme,  setProgramme]  = useState(PROGRAMMES[0]);
  const [canal,      setCanal]      = useState("WhatsApp");
  const [langue,     setLangue]     = useState("fr");
  const [result,     setResult]     = useState(null);
  const [generating, setGenerating] = useState(false);
  const [copied,     setCopied]     = useState(false);

  const generate = async () => {
    setGenerating(true);
    setResult(null);
    try {
      const data = await generateMarketingMessage({ segment, programme, canal, langue });
      setResult(data);
      onGenerated?.(data);
    } catch {
      const fallback = {
        objet:   "ESTIA — votre opportunité Station A",
        message: "Bonjour ! Station A vous accompagne pas à pas dans votre projet. Répondez pour démarrer ! 🚀",
        cta:     "Démarrer avec ESTIA",
        source:  "demo",
      };
      setResult(fallback);
      onGenerated?.(fallback);
    } finally {
      setGenerating(false);
    }
  };

  const copy = () => {
    navigator.clipboard?.writeText(result?.message ?? "");
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div style={S.card}>
      {/* Header */}
      <div style={{ marginBottom: 20 }}>
        <p style={S.sectionH}>1 — Générateur de message IA</p>
        <p style={S.sectionSub}>ESTIA rédige un message adapté à votre segment, programme, canal et langue.</p>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24 }}>
        {/* ── Form ── */}
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          {[
            { lbl: "Segment cible",   val: segment,   set: setSegment,   opts: SEGMENTS.map(s => [s, s]) },
            { lbl: "Programme cible", val: programme,  set: setProgramme,  opts: PROGRAMMES.map(p => [p, label(p)]) },
            { lbl: "Canal",           val: canal,      set: setCanal,      opts: CANAUX_GEN.map(c => [c, c]) },
            { lbl: "Langue",          val: langue,     set: setLangue,     opts: LANGUES.map(l => [l.id, l.label]) },
          ].map(({ lbl, val, set, opts }) => (
            <div key={lbl}>
              <label style={S.lbl}>{lbl}</label>
              <select style={S.select} value={val} onChange={e => set(e.target.value)}>
                {opts.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              </select>
            </div>
          ))}
          <Btn onClick={generate} disabled={generating}>
            {generating ? "Génération en cours…" : "Générer avec ESTIA →"}
          </Btn>
        </div>

        {/* ── Result panel ── */}
        <div style={{ background: "var(--db-surface-hover)", border: "1px solid var(--db-border)", borderRadius: 10, padding: 18, display: "flex", flexDirection: "column", gap: 14 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <AvatarSTIA size={26} />
            <span style={{ fontSize: 13, fontWeight: 700, color: "#F39C12" }}>Message proposé par ESTIA</span>
            {result?.source === "demo" && (
              <span style={{ marginLeft: "auto", background: "rgba(243,156,18,0.12)", color: "#F39C12", fontSize: 11, fontWeight: 600, borderRadius: 20, padding: "2px 9px" }}>
                Démo
              </span>
            )}
          </div>

          {!result ? (
            <p style={{ fontSize: 13, color: "var(--db-text-hint)", lineHeight: 1.6 }}>
              Choisissez vos critères puis cliquez sur « Générer avec ESTIA ».
            </p>
          ) : (
            <>
              <div>
                <p style={{ ...S.lbl, marginBottom: 4 }}>Objet</p>
                <p style={{ fontSize: 13, fontWeight: 600, color: "var(--db-text)" }}>{result.objet}</p>
              </div>
              <div>
                <p style={{ ...S.lbl, marginBottom: 4 }}>Message</p>
                <p style={{ whiteSpace: "pre-wrap", background: "rgba(0,0,0,0.04)", borderRadius: 8, padding: 12, fontSize: 13, color: "var(--db-text)", lineHeight: 1.6 }}>
                  {result.message}
                </p>
              </div>
              <div>
                <p style={{ ...S.lbl, marginBottom: 4 }}>Appel à l'action</p>
                <span style={{ display: "inline-block", background: "#F39C12", color: "#fff", borderRadius: 20, padding: "4px 14px", fontSize: 12, fontWeight: 700 }}>
                  {result.cta}
                </span>
              </div>
              <button
                type="button"
                onClick={copy}
                style={{ background: "transparent", border: "1px solid var(--db-border)", borderRadius: 8, padding: "6px 14px", fontSize: 12, color: copied ? "#4ade80" : "var(--db-text-muted)", cursor: "pointer", alignSelf: "flex-start" }}
              >
                {copied ? "Copié ✓" : "Copier le message"}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════════
// SECTION 2 — Recipients
// ═══════════════════════════════════════════════════════════════════════════════

function emptyRecipient() {
  return { name: "", telephone: "", email: "", language: "fr", programme: PROGRAMMES[0], opted_in_whatsapp: false, in_24h_window: false, source: "manuel" };
}

// ── Tab A: Manuel ─────────────────────────────────────────────────────────────

function TabManuel({ onAdd }) {
  const [r, setR] = useState(emptyRecipient);
  const p = (key, val) => setR(prev => ({ ...prev, [key]: val }));

  const submit = () => {
    if (!r.name && !r.telephone && !r.email) return;
    onAdd({ ...r, source: "manuel" });
    setR(emptyRecipient());
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 10 }}>
        {[["Nom", "text", "name", "Nom complet"], ["Téléphone", "tel", "telephone", "06xxxxxxxx"], ["Email", "email", "email", "email@exemple.com"]].map(([lbl, type, key, ph]) => (
          <div key={key}>
            <label style={S.lbl}>{lbl}</label>
            <input type={type} style={S.input} placeholder={ph} value={r[key]} onChange={e => p(key, e.target.value)} />
          </div>
        ))}
        <div>
          <label style={S.lbl}>Langue</label>
          <select style={S.select} value={r.language} onChange={e => p("language", e.target.value)}>
            {LANGUES.map(l => <option key={l.id} value={l.id}>{l.label}</option>)}
          </select>
        </div>
        <div>
          <label style={S.lbl}>Programme</label>
          <select style={S.select} value={r.programme} onChange={e => p("programme", e.target.value)}>
            {PROGRAMMES.map(prog => <option key={prog} value={prog}>{label(prog)}</option>)}
          </select>
        </div>
      </div>
      <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
        {[["opted_in_whatsapp", "Opt-in WhatsApp"], ["in_24h_window", "Fenêtre 24h"]].map(([key, txt]) => (
          <label key={key} style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12, color: "var(--db-text-muted)", cursor: "pointer" }}>
            <input type="checkbox" checked={r[key]} onChange={e => p(key, e.target.checked)} />
            {txt}
          </label>
        ))}
        <Btn onClick={submit} style={{ marginLeft: "auto" }}>+ Ajouter</Btn>
      </div>
    </div>
  );
}

// ── Tab B: CSV ────────────────────────────────────────────────────────────────

function TabCSV({ onAddMany }) {
  const [preview, setPreview] = useState([]);
  const [errors,  setErrors]  = useState([]);
  const fileRef = useRef();

  const handleFile = e => {
    const file = e.target.files?.[0];
    if (!file) return;
    setPreview([]);
    setErrors([]);
    Papa.parse(file, {
      header: true,
      skipEmptyLines: true,
      complete: ({ data }) => {
        const rows = [], errs = [];
        data.forEach((row, i) => {
          const n = row.nom?.trim() || "", tel = row.telephone?.trim() || "", em = row.email?.trim() || "";
          if (!n && !tel && !em) { errs.push(`Ligne ${i + 2} ignorée : tous les champs sont vides.`); return; }
          rows.push({
            name: n, telephone: tel, email: em,
            language: row.langue?.trim() || "fr",
            programme: row.programme?.trim() || PROGRAMMES[0],
            opted_in_whatsapp: false, in_24h_window: false, source: "csv",
          });
        });
        setPreview(rows);
        setErrors(errs);
      },
    });
    // reset so same file can be re-imported
    e.target.value = "";
  };

  const confirmImport = () => {
    onAddMany(preview);
    setPreview([]);
    setErrors([]);
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
        <Btn variant="green" onClick={() => fileRef.current?.click()}>📥 Importer CSV</Btn>
        <input ref={fileRef} type="file" accept=".csv,.txt" style={{ display: "none" }} onChange={handleFile} />
        <p style={{ fontSize: 11, color: "var(--db-text-hint)" }}>
          Colonnes attendues : <code style={{ color: "#F39C12" }}>nom, telephone, email, langue, programme</code>
        </p>
      </div>
      {errors.length > 0 && (
        <div style={{ background: "rgba(248,113,113,0.07)", border: "1px solid rgba(248,113,113,0.2)", borderRadius: 8, padding: 10 }}>
          {errors.map((e, i) => <p key={i} style={{ fontSize: 11, color: "#f87171", margin: "2px 0" }}>⚠ {e}</p>)}
        </div>
      )}
      {preview.length > 0 && (
        <>
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse" }}>
              <thead><tr style={{ borderBottom: "1px solid var(--db-border)" }}>
                {["Nom", "Téléphone", "Email", "Langue", "Programme"].map(h => <th key={h} style={S.th}>{h}</th>)}
              </tr></thead>
              <tbody>
                {preview.slice(0, 8).map((r, i) => (
                  <tr key={i}>
                    {[r.name, r.telephone, r.email, r.language, label(r.programme)].map((v, j) => (
                      <td key={j} style={{ ...S.td, color: j === 0 ? "var(--db-text)" : "var(--db-text-muted)" }}>{v || "—"}</td>
                    ))}
                  </tr>
                ))}
                {preview.length > 8 && (
                  <tr><td colSpan={5} style={{ ...S.td, color: "var(--db-text-hint)", fontStyle: "italic" }}>
                    … et {preview.length - 8} ligne(s) supplémentaire(s)
                  </td></tr>
                )}
              </tbody>
            </table>
          </div>
          <Btn variant="green" onClick={confirmImport} style={{ alignSelf: "flex-start" }}>
            Ajouter {preview.length} destinataire{preview.length > 1 ? "s" : ""} ✓
          </Btn>
        </>
      )}
      {preview.length === 0 && errors.length === 0 && (
        <p style={{ fontSize: 13, color: "var(--db-text-hint)" }}>
          Aucun fichier chargé. Cliquez sur « Importer CSV » pour sélectionner votre fichier.
        </p>
      )}
    </div>
  );
}

// ── Tab C: Odoo CRM ───────────────────────────────────────────────────────────

function TabOdoo({ onAddMany }) {
  const [leads,    setLeads]    = useState([]);
  const [loading,  setLoading]  = useState(false);
  const [error,    setError]    = useState(null);
  const [filtProg, setFiltProg] = useState("");
  const [filtStage,setFiltStage]= useState("Tous");
  const [selected, setSelected] = useState(new Set());

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = { limite: 100 };
      if (filtProg) params.programme = filtProg;
      const res = await fetchDashboardLeads(params);
      if (!res.odoo_disponible) throw new Error("Odoo est indisponible ou hors ligne.");
      let rows = res.leads || [];
      if (filtStage !== "Tous") rows = rows.filter(l => l.statut === filtStage);
      setLeads(rows);
      setSelected(new Set());
    } catch (e) {
      setError(e.message || "Erreur de chargement");
      setLeads([]);
    } finally {
      setLoading(false);
    }
  }, [filtProg, filtStage]);

  const toggle = id => setSelected(prev => {
    const s = new Set(prev);
    s.has(id) ? s.delete(id) : s.add(id);
    return s;
  });
  const toggleAll = () => setSelected(selected.size === leads.length ? new Set() : new Set(leads.map(l => l.id)));

  const addSelection = () => {
    const rows = leads
      .filter(l => selected.has(l.id))
      .map(l => ({
        name: l.nom || "", telephone: l.telephone || "", email: l.email || "",
        language: "fr", programme: l.programme_token || PROGRAMMES[0],
        opted_in_whatsapp: false, in_24h_window: false, source: "odoo",
      }));
    onAddMany(rows);
    setSelected(new Set());
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      <div style={{ display: "flex", gap: 10, alignItems: "flex-end", flexWrap: "wrap" }}>
        <div style={{ flex: "1 1 150px" }}>
          <label style={S.lbl}>Filtrer par programme</label>
          <select style={S.select} value={filtProg} onChange={e => setFiltProg(e.target.value)}>
            <option value="">Tous les programmes</option>
            {PROGRAMMES.map(p => <option key={p} value={p}>{label(p)}</option>)}
          </select>
        </div>
        <div style={{ flex: "1 1 150px" }}>
          <label style={S.lbl}>Filtrer par statut</label>
          <select style={S.select} value={filtStage} onChange={e => setFiltStage(e.target.value)}>
            {CRM_STAGES.map(s => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>
        <Btn variant="blue" onClick={load} disabled={loading} style={{ flexShrink: 0 }}>
          {loading ? "Chargement…" : "🔄 Charger depuis Odoo"}
        </Btn>
      </div>

      {error && (
        <p style={{ fontSize: 12, color: "#f87171", background: "rgba(248,113,113,0.07)", borderRadius: 8, padding: "8px 12px" }}>
          ⚠ {error}
        </p>
      )}

      {leads.length > 0 && (
        <>
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse" }}>
              <thead><tr style={{ borderBottom: "1px solid var(--db-border)" }}>
                <th style={S.th}><input type="checkbox" checked={selected.size === leads.length} onChange={toggleAll} /></th>
                {["Nom", "Téléphone", "Email", "Programme", "Statut"].map(h => <th key={h} style={S.th}>{h}</th>)}
              </tr></thead>
              <tbody>
                {leads.map(l => (
                  <tr key={l.id} style={{ cursor: "pointer", borderBottom: "1px solid var(--db-border)" }}
                    onClick={() => toggle(l.id)}>
                    <td style={S.td}>
                      <input type="checkbox" checked={selected.has(l.id)} onChange={() => toggle(l.id)} onClick={e => e.stopPropagation()} />
                    </td>
                    <td style={{ ...S.td, color: "var(--db-text)", fontWeight: 500 }}>{l.nom}</td>
                    <td style={{ ...S.td, color: "var(--db-text-muted)" }}>{l.telephone || "—"}</td>
                    <td style={{ ...S.td, color: "var(--db-text-muted)" }}>{l.email || "—"}</td>
                    <td style={{ ...S.td, color: "var(--db-text-muted)" }}>{l.programme || "—"}</td>
                    <td style={S.td}>
                      <span style={{ fontSize: 11, fontWeight: 600, borderRadius: 20, padding: "2px 9px", background: "rgba(100,116,139,0.12)", color: "var(--db-text-hint)" }}>
                        {l.statut}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Btn variant="blue" onClick={addSelection} disabled={selected.size === 0} style={{ alignSelf: "flex-start" }}>
            Ajouter la sélection ({selected.size})
          </Btn>
        </>
      )}

      {leads.length === 0 && !loading && !error && (
        <p style={{ fontSize: 13, color: "var(--db-text-hint)", padding: "20px 0" }}>
          Cliquez sur « Charger depuis Odoo » pour récupérer les leads du CRM.
        </p>
      )}
    </div>
  );
}

// ── Unified recipient row ─────────────────────────────────────────────────────

function RecipientRow({ r, i, onRemove }) {
  return (
    <tr style={{ borderBottom: "1px solid var(--db-border)" }}>
      <td style={{ ...S.td, color: "var(--db-text)", fontWeight: 500 }}>{r.name || "—"}</td>
      <td style={{ ...S.td, color: "var(--db-text-muted)" }}>{r.telephone || r.email || "—"}</td>
      <td style={{ ...S.td, color: "var(--db-text-hint)" }}>{r.language}</td>
      <td style={{ ...S.td, color: "var(--db-text-muted)" }}>{label(r.programme)}</td>
      <td style={S.td}><SourcePill source={r.source} /></td>
      <td style={S.td}>
        <Btn variant="danger" onClick={() => onRemove(i)}>✕</Btn>
      </td>
    </tr>
  );
}

// ── Section 2 container ───────────────────────────────────────────────────────

const REC_TABS = [
  { id: "manuel", label: "✏ Manuel"          },
  { id: "csv",    label: "📊 Import CSV"      },
  { id: "odoo",   label: "🔗 Depuis Odoo CRM" },
];

function SectionRecipients({ recipients, setRecipients }) {
  const [activeTab, setActiveTab] = useState("manuel");

  const addOne  = useCallback(r  => setRecipients(p => [...p, r]),      [setRecipients]);
  const addMany = useCallback(rs => setRecipients(p => [...p, ...rs]),  [setRecipients]);
  const remove  = useCallback(i  => setRecipients(p => p.filter((_, j) => j !== i)), [setRecipients]);

  return (
    <div style={S.card}>
      <div style={{ marginBottom: 16 }}>
        <p style={S.sectionH}>2 — Destinataires</p>
        <p style={S.sectionSub}>Ajoutez des destinataires depuis une ou plusieurs sources (les listes se cumulent).</p>
      </div>

      {/* Tab bar */}
      <div style={{ display: "flex", borderBottom: "1px solid var(--db-border)", marginBottom: 20, gap: 2 }}>
        {REC_TABS.map(t => (
          <button key={t.id} type="button" onClick={() => setActiveTab(t.id)}
            style={{
              background: "none", border: "none",
              borderBottom: `2px solid ${activeTab === t.id ? "#F39C12" : "transparent"}`,
              padding: "8px 18px",
              fontSize: 13, fontWeight: activeTab === t.id ? 700 : 400,
              color: activeTab === t.id ? "#F39C12" : "var(--db-text-muted)",
              cursor: "pointer", marginBottom: -1, whiteSpace: "nowrap",
            }}
          >
            {t.label}
          </button>
        ))}
      </div>

      {activeTab === "manuel" && <TabManuel onAdd={addOne} />}
      {activeTab === "csv"    && <TabCSV    onAddMany={addMany} />}
      {activeTab === "odoo"   && <TabOdoo   onAddMany={addMany} />}

      {/* Unified list */}
      {recipients.length > 0 && (
        <div style={{ marginTop: 24 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
            <p style={{ fontSize: 13, fontWeight: 700, color: "var(--db-text)", margin: 0 }}>
              Liste unifiée
            </p>
            <span style={{ background: "rgba(243,156,18,0.12)", color: "#F39C12", fontWeight: 700, fontSize: 12, borderRadius: 20, padding: "4px 14px" }}>
              {recipients.length} destinataire{recipients.length > 1 ? "s" : ""} sélectionné{recipients.length > 1 ? "s" : ""}
            </span>
          </div>
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse" }}>
              <thead><tr style={{ borderBottom: "1px solid var(--db-border)" }}>
                {["Nom", "Contact", "Langue", "Programme", "Source", ""].map(h => <th key={h} style={S.th}>{h}</th>)}
              </tr></thead>
              <tbody>
                {recipients.map((r, i) => <RecipientRow key={i} r={r} i={i} onRemove={remove} />)}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {recipients.length === 0 && (
        <p style={{ fontSize: 13, color: "var(--db-text-hint)", marginTop: 20, textAlign: "center", padding: "16px 0" }}>
          Aucun destinataire pour l'instant — ajoutez-en via un des onglets ci-dessus.
        </p>
      )}
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════════
// SECTION 3 — Send + History
// ═══════════════════════════════════════════════════════════════════════════════

function ProgressBar({ pct }) {
  return (
    <div style={{ width: "100%", background: "var(--db-surface-hover)", borderRadius: 6, height: 8, overflow: "hidden", marginTop: 10 }}>
      <div style={{ width: `${pct}%`, height: "100%", background: "#F39C12", borderRadius: 6, transition: "width 0.35s ease" }} />
    </div>
  );
}

function SectionEnvoi({ generated, recipients, demoMode, setDemoMode }) {
  const [canal,      setCanal]      = useState("whatsapp");
  const [sending,    setSending]    = useState(false);
  const [progress,   setProgress]   = useState(0);
  const [sendResult, setSendResult] = useState(null);
  const [history,    setHistory]    = useState([]);

  const handleSend = async () => {
    if (!generated || recipients.length === 0) return;
    setSending(true);
    setSendResult(null);
    setProgress(0);

    const ticker = setInterval(() => setProgress(p => Math.min(p + Math.floor(Math.random() * 12 + 4), 88)), 350);

    try {
      const data = await sendCampaign({
        message:   { message: generated.message, objet: generated.objet, cta: generated.cta },
        recipients,
        canal,
        demo_mode: demoMode,
      });
      clearInterval(ticker);
      setProgress(100);
      setSendResult(data);
      setHistory(prev => [{
        date:       new Date().toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" }),
        canal,
        programme:  recipients[0]?.programme || "—",
        total:      data.total    ?? recipients.length,
        sent:       data.sent     ?? 0,
        skipped:    data.skipped  ?? 0,
        failed:     data.failed   ?? 0,
        demo:       demoMode,
      }, ...prev].slice(0, 10));
    } catch {
      clearInterval(ticker);
      setProgress(100);
      // Graceful degradation: surface a disabled result for every recipient
      setSendResult({
        demo_mode: demoMode, channel: canal,
        total: recipients.length, sent: 0, skipped: 0, failed: 0, disabled: recipients.length,
        results: recipients.map(r => ({
          to: r.telephone || r.email || "—", name: r.name || "—",
          whatsapp: null, email: null,
        })),
      });
    } finally {
      setSending(false);
    }
  };

  const canSend = !!generated && recipients.length > 0 && !sending;

  return (
    <div style={S.card}>
      {/* Header row */}
      <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", flexWrap: "wrap", gap: 12, marginBottom: 20 }}>
        <div>
          <p style={S.sectionH}>3 — Envoi de la campagne</p>
          <p style={S.sectionSub}>Diffuse le message généré à tous les destinataires sélectionnés.</p>
        </div>

        {/* Démo / Production toggle */}
        <div style={{ display: "flex", alignItems: "center", gap: 10, background: "var(--db-surface-hover)", border: "1px solid var(--db-border)", borderRadius: 10, padding: "8px 14px" }}>
          <span style={{ fontSize: 12, color: demoMode ? "#F39C12" : "var(--db-text-hint)", fontWeight: demoMode ? 700 : 400 }}>
            Mode démo
          </span>
          <button type="button" onClick={() => setDemoMode(m => !m)}
            style={{ position: "relative", width: 40, height: 22, borderRadius: 11, background: demoMode ? "rgba(243,156,18,0.3)" : "#22c55e", border: "none", cursor: "pointer", flexShrink: 0 }}>
            <span style={{
              position: "absolute", top: 3,
              left: demoMode ? 3 : 21,
              width: 16, height: 16, borderRadius: "50%",
              background: demoMode ? "#F39C12" : "#fff",
              transition: "left 0.2s",
            }} />
          </button>
          <span style={{ fontSize: 12, color: !demoMode ? "#22c55e" : "var(--db-text-hint)", fontWeight: !demoMode ? 700 : 400 }}>
            Production
          </span>
        </div>
      </div>

      {/* Canal selector */}
      <div style={{ marginBottom: 18 }}>
        <label style={S.lbl}>Canal d'envoi</label>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          {CANAUX_ENVOI.map(c => (
            <button key={c.id} type="button" onClick={() => setCanal(c.id)}
              style={{
                background: canal === c.id ? "#F39C12" : "transparent",
                color:      canal === c.id ? "#fff"    : "var(--db-text-muted)",
                border:    `1px solid ${canal === c.id ? "#F39C12" : "var(--db-border)"}`,
                borderRadius: 8, padding: "6px 16px", fontSize: 12, fontWeight: 600, cursor: "pointer",
              }}>
              {c.label}
            </button>
          ))}
        </div>
      </div>

      {/* Warnings */}
      {!generated && (
        <p style={{ fontSize: 12, color: "#F39C12", background: "rgba(243,156,18,0.07)", borderRadius: 8, padding: "8px 12px", marginBottom: 12 }}>
          ⚠ Générez d'abord un message avec ESTIA (Section 1).
        </p>
      )}
      {recipients.length === 0 && (
        <p style={{ fontSize: 12, color: "#F39C12", background: "rgba(243,156,18,0.07)", borderRadius: 8, padding: "8px 12px", marginBottom: 12 }}>
          ⚠ Ajoutez des destinataires (Section 2).
        </p>
      )}

      {/* Send button */}
      <button type="button" onClick={handleSend} disabled={!canSend}
        style={{
          background: canSend ? "var(--db-accent)" : "var(--db-surface-hover)",
          color: canSend ? "#fff" : "var(--db-text-hint)",
          border: "none", borderRadius: 10, padding: "13px 28px",
          fontWeight: 700, fontSize: 14, cursor: canSend ? "pointer" : "not-allowed",
          width: "100%", transition: "background 0.2s",
        }}>
        {sending
          ? `Envoi en cours… (${progress}%)`
          : `Envoyer la campagne (${recipients.length} destinataire${recipients.length > 1 ? "s" : ""})`}
      </button>

      {sending && <ProgressBar pct={progress} />}

      {/* Results */}
      {sendResult && !sending && (
        <div style={{ marginTop: 18 }}>
          {/* Summary badges */}
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 14 }}>
            {[
              ["Envoyés",    sendResult.sent,     "rgba(74,222,128,0.12)",  "#4ade80"],
              ["Ignorés",    sendResult.skipped,  "rgba(243,156,18,0.12)",  "#F39C12"],
              ["Échecs",     sendResult.failed,   "rgba(248,113,113,0.12)", "#f87171"],
              ["Désactivés", sendResult.disabled, "rgba(100,116,139,0.12)", "#64748b"],
            ].map(([lbl, val, bg, color]) => (
              <span key={lbl} style={{ background: bg, color, fontWeight: 700, fontSize: 13, borderRadius: 8, padding: "6px 14px" }}>
                {lbl} : {val ?? 0}
              </span>
            ))}
            {sendResult.demo_mode && (
              <span style={{ marginLeft: "auto", background: "rgba(243,156,18,0.12)", color: "#F39C12", fontWeight: 700, fontSize: 12, borderRadius: 8, padding: "6px 14px" }}>
                ✓ Mode démo
              </span>
            )}
          </div>

          {/* Per-recipient table */}
          {sendResult.results?.length > 0 && (
            <div style={{ overflowX: "auto" }}>
              <table style={{ width: "100%", borderCollapse: "collapse" }}>
                <thead><tr style={{ borderBottom: "1px solid var(--db-border)" }}>
                  {["Nom", "Contact", "WhatsApp", "Email"].map(h => <th key={h} style={S.th}>{h}</th>)}
                </tr></thead>
                <tbody>
                  {sendResult.results.slice(0, 20).map((r, i) => (
                    <tr key={i} style={{ borderBottom: "1px solid var(--db-border)" }}>
                      <td style={{ ...S.td, color: "var(--db-text)", fontWeight: 500 }}>{r.name || "—"}</td>
                      <td style={{ ...S.td, color: "var(--db-text-muted)" }}>{r.to || "—"}</td>
                      <td style={S.td}>{r.whatsapp ? <StatusPill status={r.whatsapp.status} /> : <span style={{ fontSize: 11, color: "var(--db-text-hint)" }}>—</span>}</td>
                      <td style={S.td}>{r.email    ? <StatusPill status={r.email.status}    /> : <span style={{ fontSize: 11, color: "var(--db-text-hint)" }}>—</span>}</td>
                    </tr>
                  ))}
                  {sendResult.results.length > 20 && (
                    <tr><td colSpan={4} style={{ ...S.td, color: "var(--db-text-hint)", fontStyle: "italic" }}>
                      … et {sendResult.results.length - 20} résultat(s) supplémentaire(s)
                    </td></tr>
                  )}
                </tbody>
              </table>
            </div>
          )}

          {/* Meta compliance note */}
          <p style={{ fontSize: 11, color: "var(--db-text-hint)", marginTop: 10, lineHeight: 1.5 }}>
            ℹ Conformité Meta : un destinataire sans opt-in WhatsApp (ou hors fenêtre 24h sans template approuvé)
            est <strong>ignoré</strong> — c'est le comportement attendu, pas une erreur.
          </p>
        </div>
      )}

      {/* Campaign history */}
      {history.length > 0 && (
        <div style={{ marginTop: 28, borderTop: "1px solid var(--db-border)", paddingTop: 20 }}>
          <p style={{ fontSize: 13, fontWeight: 700, color: "var(--db-text)", marginBottom: 12 }}>
            Historique des campagnes (session)
          </p>
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse" }}>
              <thead><tr style={{ borderBottom: "1px solid var(--db-border)" }}>
                {["Heure", "Canal", "Programme", "Destinataires", "Envoyés", "Ignorés", "Échecs"].map(h => <th key={h} style={S.th}>{h}</th>)}
              </tr></thead>
              <tbody>
                {history.map((h, i) => (
                  <tr key={i} style={{ borderBottom: "1px solid var(--db-border)" }}>
                    <td style={{ ...S.td, color: "var(--db-text-hint)", fontFamily: "monospace" }}>{h.date}</td>
                    <td style={{ ...S.td, color: "var(--db-text)" }}>{h.canal}{h.demo ? " 🎭" : ""}</td>
                    <td style={{ ...S.td, color: "var(--db-text-muted)" }}>{label(h.programme)}</td>
                    <td style={{ ...S.td, color: "var(--db-text)" }}>{h.total}</td>
                    <td style={{ ...S.td, color: "#4ade80" }}>{h.sent}</td>
                    <td style={{ ...S.td, color: "#F39C12" }}>{h.skipped}</td>
                    <td style={{ ...S.td, color: "#f87171" }}>{h.failed}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════════
// Main export
// ═══════════════════════════════════════════════════════════════════════════════

export function CampagnesTab({ generated, setGenerated }) {
  const [recipients, setRecipients] = useState([]);
  const [demoMode,   setDemoMode]   = useState(true);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <div
        style={{
          background: "rgba(243,156,18,0.12)",
          borderLeft: "4px solid #F39C12",
          borderRadius: 8,
          color: "var(--db-text)",
          padding: 12,
          marginBottom: 0,
          fontSize: 13,
        }}
      >
        ⚠️ Note : cet envoi ne modifie pas l’étape du lead dans Odoo.
      </div>
      <SectionGenerator onGenerated={setGenerated} />
      <SectionRecipients recipients={recipients} setRecipients={setRecipients} />
      <SectionEnvoi
        generated={generated}
        recipients={recipients}
        demoMode={demoMode}
        setDemoMode={setDemoMode}
      />
    </div>
  );
}
