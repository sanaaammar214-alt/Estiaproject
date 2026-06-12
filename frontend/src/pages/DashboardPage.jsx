/**
 * DashboardPage — STATIONIA dark analytics dashboard.
 *
 * ✅ All original API calls preserved (fetchDashboardStats, Leads, Predictions).
 * ✅ Graceful degradation: mode démo (mocks) when Odoo is offline.
 * ✅ 5 tabs: Vue générale | Pipeline CRM | Chatbot | Campagnes | Power BI.
 * ✅ data-theme="dark" applies the dark CSS-variable overrides.
 */
import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { RefreshCw, Users, TrendingUp, MessageSquare, Star, LogOut } from "lucide-react";

import { useAuth } from "../context/AuthContext";

import {
  Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";

import "../styles/dashboard.css";

// ── Utilities & data ──────────────────────────────────────────────────────────
import {
  fetchDashboardLeads,
  fetchDashboardPredictions,
  fetchDashboardStats,
} from "../utils/api";
import {
  PERIODES,
  POLES,
  POLE_JSON_KEY,
  ACCENT,
  BLUE,
  TEAL,
  label,
  poleForProgramme,
} from "../utils/programmes";
import { MOCK_CHATBOT_SESSIONS, MOCK_LEADS, MOCK_PRED, MOCK_STATS } from "../utils/dashboardMocks";

// ── New dark components ───────────────────────────────────────────────────────
import { Sidebar }             from "../components/dashboard/Sidebar";
import { KpiCard }             from "../components/dashboard/KpiCard";
import { DashboardBarChart }   from "../components/dashboard/charts/BarChart";
import { DashboardDonutChart } from "../components/dashboard/charts/DonutChart";
import { SparkLine }           from "../components/dashboard/charts/SparkLine";
import { LanguageStats }       from "../components/dashboard/LanguageStats";
import { LeadsTable }          from "../components/dashboard/LeadsTable";
import { LeadsManager }        from "../components/dashboard/LeadsManager";

// ── Existing dashboard components (preserved) ────────────────────────────────
import { KpiTile, Tile }      from "../components/dashboard/Tile";
import { SlicerBar }          from "../components/dashboard/SlicerBar";
import { PoleDonut }          from "../components/dashboard/PoleDonut";
import { ProgrammeBars }      from "../components/dashboard/ProgrammeBars";
import { MonthlyArea }        from "../components/dashboard/MonthlyArea";
import { WeeklyForecast }     from "../components/dashboard/WeeklyForecast";
import { AlertsPanel }        from "../components/dashboard/AlertsPanel";
import { MarketingGenerator } from "../components/dashboard/MarketingGenerator";
import { CampaignSender }     from "../components/dashboard/CampaignSender";
import { CampagnesTab }       from "../components/dashboard/CampagnesTab";

// ── Constants ─────────────────────────────────────────────────────────────────
const FILTRES_INIT = { pole: null, programme: null, periode: "tout" };

/** Mock chatbot stats — replaced by real API when /chatbot endpoint is added. */
const MOCK_CHATBOT = {
  sessions:      { fr: 29, ar: 17, darija: 4 },
  totalSessions: 50,
  avgMessages:   6.4,
  dailyData: [
    { value: 3 }, { value: 5 }, { value: 4 }, { value: 8 }, { value: 6 },
    { value: 9 }, { value: 7 }, { value: 11 }, { value: 8 }, { value: 10 },
    { value: 12 }, { value: 9 }, { value: 14 }, { value: 11 },
  ],
};

// ── Helpers ───────────────────────────────────────────────────────────────────
function dansPeriode(dateStr, periode) {
  const p = PERIODES.find((x) => x.id === periode);
  if (!p?.jours || !dateStr) return true;
  const limite = new Date();
  limite.setDate(limite.getDate() - p.jours);
  return new Date(dateStr) >= limite;
}

function calcTendance(leadsParSemaine) {
  const counts = (leadsParSemaine || []).map((s) => s.count || 0);
  if (counts.length < 8) return null;
  const recent   = counts.slice(-4).reduce((a, b) => a + b, 0);
  const precedent = counts.slice(-8, -4).reduce((a, b) => a + b, 0);
  if (!precedent) return null;
  const pct = Math.round(((recent - precedent) / precedent) * 100);
  return { dir: pct > 0 ? "up" : pct < 0 ? "down" : "flat", pct };
}

// ── Sub-page components ────────────────────────────────────────────────────────

function VueGenerale({
  stats, leads, leadsLoading, barData, pieData, lineData, tendance,
  tauxPct, programmeTop, filters, patchFilters, onSelectBar,
}) {
  return (
    <div className="space-y-5">
      {/* Slicer */}
      <SlicerBar filters={filters} onChange={patchFilters} onClear={() => patchFilters(FILTRES_INIT)} />

      {/* KPI grid — 2 cols mobile, 4 cols desktop */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard
          icon={Users}
          label="Total Leads"
          value={stats.total_leads}
          trend={tendance?.pct ?? null}
          trendUp={tendance?.dir === "up"}
        />
        <KpiCard
          icon={TrendingUp}
          label="Taux de conversion"
          value={`${tauxPct} %`}
          trend={tauxPct >= 20 ? 4 : -8}
          trendUp={tauxPct >= 20}
        />
        <KpiCard
          icon={MessageSquare}
          label="Sessions chatbot"
          value={MOCK_CHATBOT.totalSessions}
          trend={12}
          trendUp
        />
        <KpiCard
          icon={Star}
          label="Top programme"
          value={programmeTop}
          accent
        />
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2">
          <DashboardBarChart
            data={barData}
            selected={filters.programme}
            onSelect={(tok) => onSelectBar(tok)}
          />
        </div>
        <div>
          <DashboardDonutChart data={pieData} />
        </div>
      </div>

      {/* Leads table + language stats */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 items-stretch">
        <LeadsTable leads={leads} loading={leadsLoading} />
        <div className="flex flex-col gap-4 h-full">
          <LanguageStats
            sessions={MOCK_CHATBOT.sessions}
            avgMessages={MOCK_CHATBOT.avgMessages}
          />
          <MonthlyArea data={lineData} />
        </div>
      </div>
    </div>
  );
}

function PipelineCRM({
  barData, pieData, predictions, tendance, filters, patchFilters, onSelectBar,
}) {
  return (
    <div className="space-y-5">
      <SlicerBar
        filters={filters}
        onChange={patchFilters}
        onClear={() => patchFilters(FILTRES_INIT)}
      />
      <div className="grid grid-cols-12 gap-4">
        <div className="col-span-12 lg:col-span-8">
          <ProgrammeBars
            data={barData}
            selected={filters.programme}
            onSelect={onSelectBar}
          />
        </div>
        <div className="col-span-12 lg:col-span-4">
          <PoleDonut
            data={pieData}
            selected={filters.pole}
            onSelect={(pole) => patchFilters({ pole })}
          />
        </div>
        <div className="col-span-12 lg:col-span-8">
          <WeeklyForecast
            data={predictions.leads_par_semaine || []}
            prevision={predictions.prevision_semaine_prochaine || 0}
          />
        </div>
        <div className="col-span-12 lg:col-span-4 space-y-3">
          <KpiTile
            title="Prévision S+1"
            value={predictions.prevision_semaine_prochaine ?? "—"}
            color={ACCENT}
            trend={tendance}
          />
          <KpiTile
            title="Programme en hausse"
            value={predictions.programme_en_hausse?.programme || "—"}
            color={TEAL}
          />
          <KpiTile
            title="Taux de conversion prévu"
            value={`${Math.round((predictions.taux_conversion_prevu || 0) * 100)} %`}
            color={BLUE}
          />
        </div>
        <div className="col-span-12">
          <AlertsPanel alertes={predictions.alertes} />
        </div>
      </div>
    </div>
  );
}

// ── Chatbot tab helpers ────────────────────────────────────────────────────────

const LANG_BADGE = {
  fr:     { label: "FR",     bg: "rgba(55,138,221,0.15)",  color: "#378ADD" },
  ar:     { label: "AR",     bg: "rgba(243,156,18,0.15)",  color: "#F39C12" },
  darija: { label: "Darija", bg: "rgba(29,158,117,0.15)",  color: "#1D9E75" },
};

function LangBadge({ langue }) {
  const s = LANG_BADGE[langue] ?? { label: langue, bg: "rgba(100,116,139,0.15)", color: "#94a3b8" };
  return (
    <span
      className="px-2 py-0.5 rounded-full text-[10px] font-semibold whitespace-nowrap"
      style={{ background: s.bg, color: s.color }}
    >
      {s.label}
    </span>
  );
}

function ChatbotTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  return (
    <div
      style={{
        background: "#0f1117",
        border: "1px solid #2a2f3e",
        borderRadius: 8,
        padding: "8px 12px",
        fontSize: 12,
      }}
    >
      <p style={{ color: "#94a3b8", marginBottom: 4, fontSize: 11 }}>
        {payload[0].payload.programme}
      </p>
      <p style={{ color: "#378ADD", fontWeight: 700 }}>{payload[0].value} sessions</p>
    </div>
  );
}

function ChatbotSessionsTable({ sessions }) {
  const HEADERS = ["Session ID", "Langue", "Programme détecté", "Messages", "Ville", "Date"];
  return (
    <Tile title="Sessions récentes" bodyClass="flex flex-col" className="h-full">
      <div className="overflow-x-auto -mx-1">
        <table className="w-full text-left min-w-[540px]">
          <thead>
            <tr style={{ borderBottom: "1px solid var(--db-border)" }}>
              {HEADERS.map((h) => (
                <th
                  key={h}
                  className="px-3 py-2 text-[10px] font-semibold uppercase tracking-widest"
                  style={{ color: "var(--db-text-hint)" }}
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {sessions.map((s) => (
              <tr
                key={s.session_id}
                className="transition-colors"
                style={{ borderBottom: "1px solid var(--db-border)" }}
                onMouseEnter={(e) => (e.currentTarget.style.background = "var(--db-surface-hover)")}
                onMouseLeave={(e) => (e.currentTarget.style.background = "transparent")}
              >
                <td
                  className="px-3 py-2.5 font-mono text-[11px]"
                  style={{ color: "var(--db-text-muted)" }}
                >
                  …{s.session_id.slice(-8)}
                </td>
                <td className="px-3 py-2.5">
                  <LangBadge langue={s.langue} />
                </td>
                <td
                  className="px-3 py-2.5 text-[12px]"
                  style={{ color: "var(--db-text)" }}
                >
                  {s.programme_detecte || "—"}
                </td>
                <td
                  className="px-3 py-2.5 text-[12px] tabular-nums text-right"
                  style={{ color: "var(--db-text-muted)" }}
                >
                  {s.messages}
                </td>
                <td
                  className="px-3 py-2.5 text-[12px]"
                  style={{ color: "var(--db-text-hint)" }}
                >
                  {s.ville || "—"}
                </td>
                <td
                  className="px-3 py-2.5 text-[11px] tabular-nums"
                  style={{ color: "var(--db-text-hint)" }}
                >
                  {s.date}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Tile>
  );
}

function ChatbotProgrammeChart({ sessions }) {
  const data = useMemo(() => {
    const counts = {};
    sessions.forEach((s) => {
      if (s.programme_detecte) {
        counts[s.programme_detecte] = (counts[s.programme_detecte] || 0) + 1;
      }
    });
    return Object.entries(counts)
      .map(([programme, count]) => ({ programme, count }))
      .sort((a, b) => b.count - a.count);
  }, [sessions]);

  return (
    <Tile title="Top programmes détectés par le chatbot" className="h-full">
      <ResponsiveContainer width="100%" height={Math.max(220, data.length * 38 + 24)}>
        <BarChart
          data={data}
          layout="vertical"
          margin={{ top: 0, right: 20, left: 0, bottom: 0 }}
        >
          <CartesianGrid horizontal={false} stroke="#2a2f3e" strokeDasharray="3 3" />
          <XAxis
            type="number"
            allowDecimals={false}
            axisLine={false}
            tickLine={false}
            tick={{ fill: "#64748b", fontSize: 11 }}
          />
          <YAxis
            type="category"
            dataKey="programme"
            width={110}
            axisLine={false}
            tickLine={false}
            tick={{ fill: "#94a3b8", fontSize: 11 }}
          />
          <Tooltip content={<ChatbotTooltip />} cursor={{ fill: "rgba(255,255,255,0.03)" }} />
          <Bar
            dataKey="count"
            fill="#378ADD"
            radius={[0, 4, 4, 0]}
            isAnimationActive
            animationDuration={700}
            animationEasing="ease-out"
          />
        </BarChart>
      </ResponsiveContainer>
    </Tile>
  );
}

function ChatbotTab() {
  return (
    <div className="space-y-5">
      {/* KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard
          icon={MessageSquare}
          label="Sessions totales"
          value={MOCK_CHATBOT.totalSessions}
          trend={12}
          trendUp
        />
        <KpiCard
          label="Langue majoritaire"
          value="Français"
          icon={MessageSquare}
        />
        <KpiCard
          label="Avg messages / session"
          value={MOCK_CHATBOT.avgMessages.toFixed(1)}
          icon={MessageSquare}
          accent
        />
        <KpiCard
          label="Leads capturés"
          value="10"
          trend={8}
          trendUp
          icon={Users}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Language bars */}
        <LanguageStats
          sessions={MOCK_CHATBOT.sessions}
          avgMessages={MOCK_CHATBOT.avgMessages}
        />

        {/* Daily volume sparkline */}
        <div
          className="db-card rounded-xl border p-4"
          style={{
            background:   "var(--db-surface)",
            borderColor:  "var(--db-border)",
          }}
        >
          <p
            className="text-[11px] font-semibold uppercase tracking-widest mb-1"
            style={{ color: "var(--db-text-muted)" }}
          >
            Volume journalier
          </p>
          <p
            className="text-xs mb-4"
            style={{ color: "var(--db-text-hint)" }}
          >
            Sessions chatbot ESTIA — 14 derniers jours
          </p>
          <SparkLine
            data={MOCK_CHATBOT.dailyData}
            color="#378ADD"
            height={120}
          />
          <div
            className="flex justify-between text-[10px] mt-2"
            style={{ color: "var(--db-text-hint)" }}
          >
            <span>J-14</span>
            <span>Aujourd'hui</span>
          </div>
        </div>
      </div>

      {/* Sessions table + programme chart */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 items-stretch">
        <ChatbotSessionsTable sessions={MOCK_CHATBOT_SESSIONS} />
        <ChatbotProgrammeChart sessions={MOCK_CHATBOT_SESSIONS} />
      </div>
    </div>
  );
}

// CampagnesTab is now the full 3-section component imported above.

function PowerBITab() {
  const powerBiUrl = import.meta.env.VITE_POWERBI_EMBED_URL;

  return (
    <div className="w-full h-[calc(100vh-130px)] flex flex-col gap-4 animate-fadeIn">
      
      {/* Surface principale avec effet de profondeur */}
      <div 
        className="flex-1 w-full rounded-2xl overflow-hidden relative shadow-[0_0_40px_rgba(0,0,0,0.5)] border transition-all duration-500"
        style={{ 
          background: "#090b10", // Surface ultra sombre pour masquer le chargement
          borderColor: "rgba(255, 255, 255, 0.05)",
          // Effet de lueur subtile sur les bords
          boxShadow: "inset 0 0 20px rgba(0,0,0,0.8), 0 4px 20px rgba(0,0,0,0.4)"
        }}
      >
        {powerBiUrl ? (
          <iframe
            title="STATIONIA Power BI Analytics"
            src={powerBiUrl}
            frameBorder="0"
            className="w-full h-full absolute inset-0 opacity-0 animate-delayedFadeIn"
            scrolling="no" 
            style={{
              border: "none",
              // Le filtre suivant peut aider à harmoniser les couleurs si besoin
              filter: "contrast(1.05) brightness(1.02)",
            }}
            onLoad={(e) => e.target.classList.remove('opacity-0')}
            allowFullScreen={true}
          />
        ) : (
          <div className="flex flex-col items-center justify-center h-full">
            <RefreshCw className="animate-spin text-amber-500/20 w-12 h-12" />
          </div>
        )}
      </div>

      {/* Barre de statut "Service Live" */}
      <div 
        className="rounded-xl border px-4 py-2 flex items-center justify-between"
        style={{ 
          background: "rgba(255, 255, 255, 0.02)", 
          borderColor: "rgba(255, 255, 255, 0.05)",
          backdropFilter: "blur(10px)"
        }}
      >
        <div className="flex items-center gap-2">
          <div className="w-2 h-2 rounded-full bg-amber-500 animate-pulse" />
          <span className="text-[10px] font-bold tracking-widest uppercase text-amber-500/80">
            Interface Analytique Décisionnelle — Station A
          </span>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-[10px] text-gray-500 font-mono">ID: e3ec28...64</span>
          <div className="h-3 w-[1px] bg-gray-800" />
          <span className="text-[10px] text-gray-500">Mise à jour: Temps réel</span>
        </div>
      </div>

    </div>
  );
}
// ── Main page ─────────────────────────────────────────────────────────────────

function DashboardPage() {
  const { logout } = useAuth();
  const navigate = useNavigate();
  const handleLogout = useCallback(() => {
    logout();
    navigate("/login", { replace: true });
  }, [logout, navigate]);

  const [tab,          setTab]          = useState("vue-generale");
  const [loading,      setLoading]      = useState(true);
  const [leadsLoading, setLeadsLoading] = useState(false);
  const [demo,         setDemo]         = useState(false);
  const [stats,        setStats]        = useState(MOCK_STATS);
  const [rawLeads,     setRawLeads]     = useState(MOCK_LEADS);
  const [predictions,  setPredictions]  = useState(MOCK_PRED);
  const [filters,      setFilters]      = useState(FILTRES_INIT);
  const [updatedAt,    setUpdatedAt]    = useState(null);
  const [reloadKey,    setReloadKey]    = useState(0);
  const [generated,    setGenerated]    = useState(null);

  // ── Data fetching: stats + predictions ────────────────────────────────────
  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      try {
        const [s, p] = await Promise.all([
          fetchDashboardStats(),
          fetchDashboardPredictions(),
        ]);
        if (cancelled) return;
        const offline = !s?.odoo_disponible;
        setDemo(offline);
        setStats(offline ? MOCK_STATS : s);
        setPredictions(offline ? MOCK_PRED : p);
      } catch {
        if (!cancelled) {
          setDemo(true);
          setStats(MOCK_STATS);
          setPredictions(MOCK_PRED);
        }
      } finally {
        if (!cancelled) {
          setUpdatedAt(new Date());
          setLoading(false);
        }
      }
    })();
    return () => { cancelled = true; };
  }, [reloadKey]);

  // ── Data fetching: leads (real mode only) ─────────────────────────────────
  useEffect(() => {
    if (demo) return undefined;
    let cancelled = false;
    (async () => {
      setLeadsLoading(true);
      try {
        const res = await fetchDashboardLeads({
          limite:     50,
          pole:       filters.pole,
          programme:  filters.programme,
        });
        if (!cancelled) setRawLeads(res?.leads?.length ? res.leads : MOCK_LEADS);
      } catch {
        if (!cancelled) setRawLeads(MOCK_LEADS);
      } finally {
        if (!cancelled) setLeadsLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [demo, filters.pole, filters.programme, reloadKey]);

  // ── Derived data ──────────────────────────────────────────────────────────
  const leads = useMemo(() => {
    const source = demo
      ? MOCK_LEADS.filter((l) => {
          if (filters.pole      && l.pole !== filters.pole) return false;
          if (filters.programme && l.programme.replace(/ /g, "_") !== filters.programme) return false;
          return true;
        })
      : rawLeads;
    return source.filter((l) => dansPeriode(l.date, filters.periode));
  }, [demo, rawLeads, filters]);

  const pieData = useMemo(() => {
    const p = stats.leads_par_pole || {};
    return POLES.map((nom) => ({ name: nom, value: p[POLE_JSON_KEY[nom]] || 0 }));
  }, [stats]);

  const barData = useMemo(() => {
    const entries = Object.entries(stats.leads_par_programme || {});
    return entries
      .filter(([tok]) => !filters.pole || poleForProgramme(tok) === filters.pole)
      .map(([tok, cnt]) => ({ token: tok, programme: label(tok), leads: cnt }))
      .sort((a, b) => b.leads - a.leads);
  }, [stats, filters.pole]);

  const lineData = useMemo(
    () =>
      (predictions.tendance_mensuelle || stats.leads_par_mois || []).map((m) => ({
        mois:  m.mois,
        leads: m.count,
      })),
    [predictions, stats]
  );

  const tendance = useMemo(
    () => calcTendance(predictions.leads_par_semaine),
    [predictions]
  );

  const programmeTop = useMemo(() => {
    const entries = Object.entries(stats.leads_par_programme || {});
    if (!entries.length) return "—";
    return label(entries.reduce((a, b) => (b[1] > a[1] ? b : a))[0]);
  }, [stats]);

  const tauxPct = Math.round((stats.taux_conversion || 0) * 100);

  const patchFilters = useCallback(
    (patch) => setFilters((f) => ({ ...f, ...patch })),
    []
  );
  const onSelectBar = useCallback(
    (tok) => patchFilters({ programme: tok }),
    [patchFilters]
  );
  const refresh = useCallback(() => setReloadKey((k) => k + 1), []);

  // ── Render ────────────────────────────────────────────────────────────────
  return (
    <div
      data-theme="dark"
      className="flex min-h-screen"
      style={{ background: "var(--db-bg)", color: "var(--db-text)" }}
    >
      <Sidebar activeTab={tab} onTabChange={setTab} />

      {/* Main area — offset left on desktop, extra bottom padding on mobile for bottom nav */}
      <div className="flex-1 min-w-0 md:ml-[200px] pb-16 md:pb-0">

        {/* ── Topbar ─────────────────────────────────────────────── */}
        <header
          className="sticky top-0 z-30 flex items-center justify-between gap-3 px-5 py-3"
          style={{
            background:   "var(--db-surface)",
            borderBottom: "1px solid var(--db-border)",
          }}
        >
          {/* Left — spacer for mobile hamburger */}
          <div className="flex items-center gap-2 md:gap-0">
            <span className="md:hidden w-8" />
            <div className="flex items-center gap-2">
              <span
                className="font-semibold text-[15px]"
                style={{ color: "var(--db-text)" }}
              >
                {{
                  "vue-generale": "Vue Générale",
                  leads:          "Leads",
                  pipeline:       "Pipeline CRM",
                  chatbot:        "Chatbot ESTIA",
                  campagnes:      "Campagnes Marketing",
                  powerbi:        "Power BI",
                }[tab] ?? "Dashboard"}
              </span>
              {/* Live badge */}
              <span
                className="flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold"
                style={{
                  background: "rgba(74,222,128,0.12)",
                  color:      "var(--db-success)",
                }}
              >
                <span
                  className="w-1.5 h-1.5 rounded-full"
                  style={{ background: "var(--db-success)" }}
                />
                Live
              </span>
            </div>
          </div>

          {/* Right — meta + controls */}
          <div className="flex items-center gap-2.5 flex-shrink-0">
            {demo && (
              <span
                className="hidden sm:inline rounded-full px-3 py-1 text-xs font-semibold"
                style={{
                  background: "rgba(243,156,18,0.12)",
                  color:      "var(--db-accent)",
                }}
              >
                Mode démo
              </span>
            )}
            {updatedAt && (
              <span
                className="hidden sm:inline text-[11px]"
                style={{ color: "var(--db-text-hint)" }}
              >
                {updatedAt.toLocaleDateString("fr-FR", {
                  day:   "2-digit",
                  month: "short",
                })}
                {" · "}
                {updatedAt.toLocaleTimeString("fr-FR", {
                  hour:   "2-digit",
                  minute: "2-digit",
                })}
              </span>
            )}
            <button
              type="button"
              onClick={refresh}
              className="flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors"
              style={{
                borderColor: "var(--db-border)",
                color:       "var(--db-text-muted)",
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.borderColor = "var(--db-accent)";
                e.currentTarget.style.color       = "var(--db-accent)";
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.borderColor = "var(--db-border)";
                e.currentTarget.style.color       = "var(--db-text-muted)";
              }}
            >
              <RefreshCw size={12} />
              <span className="hidden sm:inline">Actualiser</span>
            </button>
            <button
              type="button"
              onClick={handleLogout}
              className="flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors"
              style={{
                borderColor: "var(--db-border)",
                color:       "var(--db-text-muted)",
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.borderColor = "var(--db-danger, #f87171)";
                e.currentTarget.style.color       = "var(--db-danger, #f87171)";
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.borderColor = "var(--db-border)";
                e.currentTarget.style.color       = "var(--db-text-muted)";
              }}
            >
              <LogOut size={12} />
              <span className="hidden sm:inline">Déconnexion</span>
            </button>
          </div>
        </header>

        {/* ── Content ────────────────────────────────────────────── */}
        <main className="mx-auto w-full max-w-7xl px-4 sm:px-5 py-5">
          {loading ? (
            <LoadingScreen />
          ) : (
            <>
              {tab === "vue-generale" && (
                <VueGenerale
                  stats={stats}
                  leads={leads}
                  leadsLoading={leadsLoading}
                  barData={barData}
                  pieData={pieData}
                  lineData={lineData}
                  tendance={tendance}
                  tauxPct={tauxPct}
                  programmeTop={programmeTop}
                  filters={filters}
                  patchFilters={patchFilters}
                  onSelectBar={onSelectBar}
                />
              )}

              {tab === "leads" && <LeadsManager demo={demo} />}

              {tab === "pipeline" && (
                <PipelineCRM
                  barData={barData}
                  pieData={pieData}
                  predictions={predictions}
                  tendance={tendance}
                  filters={filters}
                  patchFilters={patchFilters}
                  onSelectBar={onSelectBar}
                />
              )}

              {tab === "chatbot" && <ChatbotTab />}

              {tab === "campagnes" && (
                <CampagnesTab
                  generated={generated}
                  setGenerated={setGenerated}
                />
              )}

              {tab === "powerbi" && <PowerBITab />}
            </>
          )}
        </main>
      </div>
    </div>
  );
}

function LoadingScreen() {
  return (
    <div className="space-y-5">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[0, 1, 2, 3].map((i) => (
          <KpiCard key={i} isLoading />
        ))}
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div
          className="lg:col-span-2 rounded-xl border db-skeleton"
          style={{ height: 300, borderColor: "var(--db-border)" }}
        />
        <div
          className="rounded-xl border db-skeleton"
          style={{ height: 300, borderColor: "var(--db-border)" }}
        />
      </div>
    </div>
  );
}

export default DashboardPage;
