import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import AvatarSTIA from "../components/AvatarSTIA";
import logo from "../assets/logo.png";
import { API_URL } from "../utils/api";

// Palette ESTIA (alignée sur index.css @theme).
const ACCENT = "#E8611A";
const TEAL = "#00A896";
const BLUE = "#4A90D9";
const POLE_COLORS = [ACCENT, TEAL, BLUE];

// Les 11 programmes (tokens) pour le sélecteur marketing.
const PROGRAMMES = [
  "Fikra", "CFYE", "Tamwil", "Wajed", "INDH", "Fundpreneur_INDH",
  "Lalla_Home", "CraftPreneur", "BoostJob", "Robotika", "Digipreneur",
];
const SEGMENTS = [
  "Femmes entrepreneurs", "Jeunes 18-35", "Artisans", "Chercheurs emploi", "Porteurs projets",
];
const CANAUX = ["WhatsApp", "Email", "SMS"];

const TABS = [
  { id: "analyse", icon: "📊", label: "Analyse" },
  { id: "predictions", icon: "🔮", label: "Prédictions" },
  { id: "marketing", icon: "📣", label: "Marketing IA" },
];

const label = (token) => (token || "").replace(/_/g, " ");

// --- Données mockées (mode démo si Odoo hors ligne) -------------------------
const MOCK_STATS = {
  total_leads: 247,
  leads_par_pole: { B2G: 120, B2B_B2C: 85, Twiza: 42 },
  leads_par_programme: {
    Fikra: 60, CFYE: 30, Tamwil: 25, Wajed: 20, INDH: 35, Fundpreneur_INDH: 15,
    Lalla_Home: 22, CraftPreneur: 18, BoostJob: 12, Robotika: 10, Digipreneur: 8,
  },
  leads_par_mois: [
    { mois: "Janvier 2026", count: 28 }, { mois: "Février 2026", count: 41 },
    { mois: "Mars 2026", count: 53 }, { mois: "Avril 2026", count: 47 },
    { mois: "Mai 2026", count: 78 },
  ],
  taux_conversion: 0.23,
};
const MOCK_LEADS = [
  { nom: "Fatima Zahra", programme: "Lalla Home", pole: "B2G", date: "2026-06-04", statut: "Qualifié par ESTIA" },
  { nom: "Youssef El Amrani", programme: "Fikra", pole: "B2G", date: "2026-06-04", statut: "Nouveau lead" },
  { nom: "Coopérative Tissus", programme: "CraftPreneur", pole: "Twiza", date: "2026-06-03", statut: "Inscrit au programme" },
  { nom: "Salma Bennani", programme: "Digipreneur", pole: "B2B/B2C", date: "2026-06-03", statut: "En cours de traitement" },
  { nom: "Karim Idrissi", programme: "BoostJob", pole: "B2B/B2C", date: "2026-06-02", statut: "Converti" },
];
const MOCK_PRED = {
  prevision_semaine_prochaine: 64,
  programme_en_hausse: { programme: "Lalla Home", croissance: 9 },
  taux_conversion_prevu: 0.23,
  tendance_mensuelle: MOCK_STATS.leads_par_mois,
  alertes: [{ niveau: "vert", message: "Tendance saine, aucun signal d'alerte." }],
};

// --- Petits composants -------------------------------------------------------
function KpiCard({ value, title, color }) {
  return (
    <div className="rounded-xl border border-border bg-surface p-5 shadow-sm">
      <p className="text-3xl font-extrabold" style={{ color }}>{value}</p>
      <p className="mt-1 text-sm text-muted">{title}</p>
    </div>
  );
}

const ALERT_STYLE = {
  rouge: { bg: "#FDECEC", border: "#E5484D", text: "#B42318", dot: "#E5484D", icon: "🔴" },
  orange: { bg: "#FFF4E5", border: "#E8611A", text: "#B45309", dot: "#E8611A", icon: "🟠" },
  vert: { bg: "#E6F7F0", border: "#00C896", text: "#067647", dot: "#00C896", icon: "🟢" },
};

function AlertItem({ niveau, message }) {
  const s = ALERT_STYLE[niveau] || ALERT_STYLE.vert;
  return (
    <div
      className="flex items-center gap-3 rounded-lg border px-4 py-3 text-sm"
      style={{ background: s.bg, borderColor: s.border, color: s.text }}
    >
      <span>{s.icon}</span>
      <span className="font-medium">{message}</span>
    </div>
  );
}

/**
 * Page /dashboard — tableau de bord ESTIA (Analyse, Prédictions, Marketing IA).
 * Dégradation gracieuse : si l'API Odoo est hors ligne, affiche des données mockées
 * avec un badge « Mode démo ».
 */
function DashboardPage() {
  const [tab, setTab] = useState("analyse");
  const [loading, setLoading] = useState(true);
  const [demo, setDemo] = useState(false);
  const [stats, setStats] = useState(MOCK_STATS);
  const [leads, setLeads] = useState(MOCK_LEADS);
  const [predictions, setPredictions] = useState(MOCK_PRED);

  // Chargement initial des trois sources (avec repli mock en cas d'indisponibilité).
  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [s, l, p] = await Promise.all([
          fetch(`${API_URL}/dashboard/stats`).then((r) => r.json()),
          fetch(`${API_URL}/dashboard/leads?limite=20`).then((r) => r.json()),
          fetch(`${API_URL}/dashboard/predictions`).then((r) => r.json()),
        ]);
        if (cancelled) return;
        const offline = !s?.odoo_disponible;
        setDemo(offline);
        setStats(offline ? MOCK_STATS : s);
        setLeads(offline || !l?.leads?.length ? MOCK_LEADS : l.leads);
        setPredictions(offline ? MOCK_PRED : p);
      } catch {
        if (cancelled) return;
        setDemo(true);
        setStats(MOCK_STATS);
        setLeads(MOCK_LEADS);
        setPredictions(MOCK_PRED);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, []);

  // Données dérivées pour les graphiques.
  const barData = useMemo(
    () =>
      Object.entries(stats.leads_par_programme || {}).map(([k, v]) => ({
        programme: label(k),
        leads: v,
      })),
    [stats]
  );
  const pieData = useMemo(() => {
    const p = stats.leads_par_pole || {};
    return [
      { name: "B2G", value: p.B2G || 0 },
      { name: "B2B/B2C", value: p.B2B_B2C || 0 },
      { name: "Twiza", value: p.Twiza || 0 },
    ];
  }, [stats]);
  const lineData = useMemo(
    () => (predictions.tendance_mensuelle || stats.leads_par_mois || []).map((m) => ({
      mois: m.mois,
      leads: m.count,
    })),
    [predictions, stats]
  );

  // KPI dérivés.
  const today = new Date().toISOString().slice(0, 10);
  const leadsAujourdhui = demo ? 12 : leads.filter((l) => l.date === today).length;
  const programmeTop = useMemo(() => {
    const entries = Object.entries(stats.leads_par_programme || {});
    if (!entries.length) return "—";
    return label(entries.reduce((a, b) => (b[1] > a[1] ? b : a))[0]);
  }, [stats]);
  const tauxPct = Math.round((stats.taux_conversion || 0) * 100);

  return (
    <div className="flex min-h-screen bg-bg-soft text-text">
      {/* ----------------------- Sidebar ----------------------- */}
      <aside className="sticky top-0 flex h-screen w-16 flex-col items-center gap-2 bg-navy py-6 sm:w-56 sm:items-stretch sm:px-4">
        <div className="mb-6 flex items-center justify-center gap-2 sm:justify-start">
          <AvatarSTIA size={28} />
          <img
            src={logo}
            alt="Station A"
            className="hidden h-7 w-auto brightness-0 invert sm:inline-block"
          />
        </div>
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setTab(t.id)}
            className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition-colors ${
              tab === t.id ? "bg-accent text-white" : "text-white/70 hover:bg-white/10"
            }`}
          >
            <span className="text-lg">{t.icon}</span>
            <span className="hidden sm:inline">{t.label}</span>
          </button>
        ))}
        <Link
          to="/"
          className="mt-auto flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-white/60 transition-colors hover:bg-white/10"
        >
          <span className="text-lg">←</span>
          <span className="hidden sm:inline">Accueil</span>
        </Link>
      </aside>

      {/* ----------------------- Contenu ----------------------- */}
      <div className="flex-1">
        {/* Header */}
        <header className="flex items-center justify-between border-b border-border bg-surface px-6 py-3.5">
          <div className="flex items-center gap-3">
            <AvatarSTIA size={28} />
            <img src={logo} alt="Station A" className="h-7 w-auto" />
            <span className="text-sm font-medium text-muted">— Dashboard ESTIA</span>
          </div>
          <div className="flex items-center gap-3">
            {demo && (
              <span className="rounded-full bg-accent-soft px-3 py-1 text-xs font-semibold text-accent">
                Mode démo
              </span>
            )}
            <span className="flex items-center gap-1.5 text-xs text-muted">
              <span className="h-2 w-2 animate-pulse rounded-full bg-success" /> Temps réel
            </span>
          </div>
        </header>

        <main className="mx-auto w-full max-w-6xl px-6 py-8">
          {loading ? (
            <p className="text-sm text-muted">Chargement du tableau de bord…</p>
          ) : tab === "analyse" ? (
            <>
              {/* KPI */}
              <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
                <KpiCard value={stats.total_leads} title="Total leads" color={ACCENT} />
                <KpiCard value={leadsAujourdhui} title="Leads aujourd'hui" color="#00C896" />
                <KpiCard value={`${tauxPct} %`} title="Taux de conversion" color={BLUE} />
                <KpiCard value={programmeTop} title="Programme top" color={ACCENT} />
              </div>

              {/* Graphiques */}
              <div className="mt-6 grid gap-6 lg:grid-cols-3">
                <div className="rounded-xl border border-border bg-surface p-5 shadow-sm lg:col-span-2">
                  <h3 className="mb-4 text-sm font-semibold text-text">Leads par programme</h3>
                  <ResponsiveContainer width="100%" height={280}>
                    <BarChart data={barData} margin={{ top: 4, right: 8, left: -16, bottom: 40 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#eee" />
                      <XAxis dataKey="programme" angle={-35} textAnchor="end" height={60} tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="leads" fill={ACCENT} radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>

                <div className="rounded-xl border border-border bg-surface p-5 shadow-sm">
                  <h3 className="mb-4 text-sm font-semibold text-text">Répartition par pôle</h3>
                  <ResponsiveContainer width="100%" height={280}>
                    <PieChart>
                      <Pie data={pieData} dataKey="value" nameKey="name" cx="50%" cy="45%" outerRadius={80} label>
                        {pieData.map((entry, i) => (
                          <Cell key={entry.name} fill={POLE_COLORS[i % POLE_COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip />
                      <Legend />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Tableau leads récents */}
              <div className="mt-6 overflow-hidden rounded-xl border border-border bg-surface shadow-sm">
                <h3 className="border-b border-border px-5 py-4 text-sm font-semibold text-text">
                  Leads récents
                </h3>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="bg-surface-2 text-xs uppercase text-muted-2">
                      <tr>
                        <th className="px-5 py-3">Nom</th>
                        <th className="px-5 py-3">Programme</th>
                        <th className="px-5 py-3">Pôle</th>
                        <th className="px-5 py-3">Date</th>
                        <th className="px-5 py-3">Statut Odoo</th>
                      </tr>
                    </thead>
                    <tbody>
                      {leads.map((l, i) => (
                        <tr key={i} className="border-t border-border">
                          <td className="px-5 py-3 font-medium text-text">{l.nom}</td>
                          <td className="px-5 py-3 text-muted">{l.programme}</td>
                          <td className="px-5 py-3">
                            <span className="rounded-full bg-accent-soft px-2.5 py-0.5 text-xs font-medium text-accent">
                              {l.pole}
                            </span>
                          </td>
                          <td className="px-5 py-3 text-muted-2">{l.date}</td>
                          <td className="px-5 py-3 text-muted">{l.statut}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          ) : tab === "predictions" ? (
            <>
              <div className="rounded-xl border border-border bg-surface p-5 shadow-sm">
                <h3 className="mb-4 text-sm font-semibold text-text">Tendance des leads par mois</h3>
                <ResponsiveContainer width="100%" height={300}>
                  <LineChart data={lineData} margin={{ top: 4, right: 16, left: -16, bottom: 4 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#eee" />
                    <XAxis dataKey="mois" tick={{ fontSize: 11 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Line type="monotone" dataKey="leads" stroke={ACCENT} strokeWidth={3} dot={{ r: 4 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>

              <div className="mt-6 grid gap-4 sm:grid-cols-3">
                <KpiCard
                  value={predictions.prevision_semaine_prochaine ?? "—"}
                  title="Leads semaine prochaine (prévision)"
                  color={ACCENT}
                />
                <KpiCard
                  value={predictions.programme_en_hausse?.programme || "—"}
                  title="Programme en hausse"
                  color={TEAL}
                />
                <KpiCard
                  value={`${Math.round((predictions.taux_conversion_prevu || 0) * 100)} %`}
                  title="Taux de conversion prévu"
                  color={BLUE}
                />
              </div>

              <div className="mt-6 space-y-3">
                <h3 className="text-sm font-semibold text-text">Alertes</h3>
                {(predictions.alertes || []).map((a, i) => (
                  <AlertItem key={i} niveau={a.niveau} message={a.message} />
                ))}
              </div>
            </>
          ) : (
            <MarketingTab />
          )}
        </main>
      </div>
    </div>
  );
}

// --- Onglet Marketing IA -----------------------------------------------------
function MarketingTab() {
  const [segment, setSegment] = useState(SEGMENTS[0]);
  const [programme, setProgramme] = useState(PROGRAMMES[0]);
  const [canal, setCanal] = useState(CANAUX[0]);
  const [result, setResult] = useState(null);
  const [generating, setGenerating] = useState(false);
  const [copied, setCopied] = useState(false);

  const selectClass =
    "w-full rounded-lg border border-border bg-surface px-4 py-2.5 text-sm text-text focus:border-accent focus:outline-none";

  const handleGenerate = async () => {
    setGenerating(true);
    setResult(null);
    setCopied(false);
    try {
      const res = await fetch(`${API_URL}/dashboard/marketing/message`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ segment, programme, canal }),
      });
      setResult(await res.json());
    } catch {
      setResult({
        objet: "Service indisponible",
        message: "Impossible de joindre ESTIA pour le moment. Réessayez dans un instant.",
        cta: "Réessayer",
        source: "demo",
      });
    } finally {
      setGenerating(false);
    }
  };

  const handleCopy = () => {
    if (!result) return;
    navigator.clipboard?.writeText(result.message || "");
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      {/* Formulaire */}
      <div className="rounded-xl border border-border bg-surface p-6 shadow-sm">
        <h3 className="text-base font-semibold text-text">Générateur de message marketing</h3>
        <p className="mt-1 text-sm text-muted">
          ESTIA rédige un message adapté à votre segment, programme et canal.
        </p>

        <div className="mt-5 space-y-4">
          <div>
            <label className="mb-1.5 block text-sm font-medium text-muted">Segment</label>
            <select className={selectClass} value={segment} onChange={(e) => setSegment(e.target.value)}>
              {SEGMENTS.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1.5 block text-sm font-medium text-muted">Programme cible</label>
            <select className={selectClass} value={programme} onChange={(e) => setProgramme(e.target.value)}>
              {PROGRAMMES.map((p) => (
                <option key={p} value={p}>{label(p)}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1.5 block text-sm font-medium text-muted">Canal</label>
            <select className={selectClass} value={canal} onChange={(e) => setCanal(e.target.value)}>
              {CANAUX.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
          <button
            type="button"
            onClick={handleGenerate}
            disabled={generating}
            className="w-full rounded-full bg-accent px-6 py-3 text-sm font-semibold text-white transition-colors hover:bg-accent-hover disabled:opacity-50"
          >
            {generating ? "Génération…" : "Générer avec ESTIA →"}
          </button>
        </div>
      </div>

      {/* Résultat */}
      <div className="rounded-xl border border-border bg-surface p-6 shadow-sm">
        <div className="mb-3 flex items-center gap-2">
          <AvatarSTIA size={28} />
          <span className="text-sm font-bold text-accent">Message proposé par ESTIA</span>
          {result?.source === "demo" && (
            <span className="ml-auto rounded-full bg-accent-soft px-2.5 py-0.5 text-[11px] font-semibold text-accent">
              Mode démo
            </span>
          )}
        </div>

        {!result ? (
          <p className="text-sm text-muted-2">
            Choisissez vos critères puis cliquez sur « Générer avec ESTIA ».
          </p>
        ) : (
          <div className="space-y-3">
            <div>
              <p className="text-xs uppercase tracking-wide text-muted-2">Objet</p>
              <p className="text-sm font-semibold text-text">{result.objet}</p>
            </div>
            <div>
              <p className="text-xs uppercase tracking-wide text-muted-2">Message</p>
              <p className="whitespace-pre-wrap rounded-lg bg-surface-2 p-3 text-sm text-text">
                {result.message}
              </p>
            </div>
            <div>
              <p className="text-xs uppercase tracking-wide text-muted-2">Appel à l'action</p>
              <span className="inline-block rounded-full bg-accent px-4 py-1.5 text-sm font-semibold text-white">
                {result.cta}
              </span>
            </div>
            <button
              type="button"
              onClick={handleCopy}
              className="mt-2 rounded-full border border-border px-4 py-2 text-sm text-muted transition-colors hover:border-accent hover:text-accent"
            >
              {copied ? "Copié ✓" : "Copier le message"}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

export default DashboardPage;
