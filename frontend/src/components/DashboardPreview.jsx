import { useEffect, useState } from "react";
import {
  AreaChart, Area, BarChart, Bar,
  XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Cell, PieChart, Pie, Legend
} from "recharts";
import { API_URL } from "../utils/api";

const ORANGE = "#E8611A";
const ORANGE_LIGHT = "#FF8C42";
const NAVY = "#0D1B2A";

const MOCK_STATS = {
  total_leads: 24,
  leads_aujourd_hui: 3,
  taux_conversion: 0.34,
  programme_top: "Lalla Home",
  leads_par_pole: { B2G: 14, B2B_B2C: 7, Twiza: 3 },
  leads_par_programme: {
    "Lalla Home": 8, Fikra: 5, CraftPreneur: 3,
    CFYE: 3, BoostJob: 2, Robotika: 2, Digipreneur: 1,
  },
};

const AREA_DATA = [
  { mois: "Jan", leads: 2 },
  { mois: "Fév", leads: 4 },
  { mois: "Mar", leads: 3 },
  { mois: "Avr", leads: 7 },
  { mois: "Mai", leads: 5 },
  { mois: "Jun", leads: 9 },
  { mois: "Jul", leads: 12 },
  { mois: "Aoû", leads: 8 },
  { mois: "Sep", leads: 14 },
  { mois: "Oct", leads: 11 },
  { mois: "Nov", leads: 18 },
  { mois: "Déc", leads: 24 },
];

const POLE_COLORS = { B2G: ORANGE, "B2B/B2C": "#4A90D9", Twiza: "#00A896" };

function KpiCard({ value, label, trend }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/5 p-6">
      <p className="text-3xl font-black text-[#E8611A]">{value}</p>
      <p className="mt-1 text-sm text-white/70">{label}</p>
      {trend && <p className="mt-2 text-xs text-emerald-400">{trend}</p>}
    </div>
  );
}

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-xl border border-white/10 bg-[#0D1B2A] px-4 py-2 text-sm shadow-lg">
      <p className="mb-1 font-semibold text-white">{label}</p>
      {payload.map((p, i) => (
        <p key={i} style={{ color: p.color }}>{p.name} : {p.value}</p>
      ))}
    </div>
  );
}

export default function DashboardPreview() {
  const [stats, setStats] = useState(MOCK_STATS);
  const [demo, setDemo] = useState(true);

  useEffect(() => {
    let cancelled = false;
    fetch(`${API_URL}/dashboard/stats`)
      .then(r => r.ok ? r.json() : null)
      .then(data => {
        if (cancelled || !data || data.odoo_disponible === false) return;
        setStats(data);
        setDemo(false);
      })
      .catch(() => {});
    return () => { cancelled = true; };
  }, []);

  const totalLeads = stats?.total_leads ?? 0;
  const leadsAujourdhui = stats?.leads_aujourd_hui ?? 0;
  const taux = Math.round((stats?.taux_conversion ?? 0) * 100);
  const programmeTop = stats?.programme_top ?? "—";

  const barData = Object.entries(stats?.leads_par_programme || {})
    .map(([k, v]) => ({ name: k.replace(/_/g, " "), leads: v }))
    .sort((a, b) => b.leads - a.leads)
    .slice(0, 6);

  const pieData = Object.entries(stats?.leads_par_pole || {})
    .map(([k, v]) => ({ name: k === "B2B_B2C" ? "B2B/B2C" : k, value: v }))
    .filter(d => d.value > 0);

  return (
    <div className="mx-auto max-w-6xl">
      {demo && (
        <p className="mb-6 text-center text-xs text-white/30 uppercase tracking-widest">
          Mode démo · données illustratives
        </p>
      )}

      {/* KPI */}
      <div className="grid grid-cols-2 gap-4 mb-8 lg:grid-cols-4">
        <KpiCard value={totalLeads}         label="Leads total"          trend="↑ +12% ce mois" />
        <KpiCard value={leadsAujourdhui}    label="Leads aujourd'hui"    />
        <KpiCard value={`${taux}%`}         label="Taux de conversion"   />
        <KpiCard value={programmeTop}       label="Programme phare"      />
      </div>

      {/* Area chart + Donut */}
      <div className="grid grid-cols-1 gap-6 mb-6 lg:grid-cols-3">

        {/* Area chart — 2/3 */}
        <div className="lg:col-span-2 rounded-2xl border border-white/10 bg-white/5 p-6">
          <p className="mb-1 text-sm font-semibold text-white">Évolution des leads</p>
          <p className="mb-4 text-xs text-white/40">12 derniers mois</p>
          <div style={{ height: 220, minHeight: "300px" }}>
            <ResponsiveContainer width="100%" height={300}>
              <AreaChart data={AREA_DATA} margin={{ top: 4, right: 8, left: -20, bottom: 0 }}>
                <defs>
                  <linearGradient id="grad-leads" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%"  stopColor={ORANGE} stopOpacity={0.3}/>
                    <stop offset="95%" stopColor={ORANGE} stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="rgba(255,255,255,0.06)" strokeDasharray="3 3" vertical={false}/>
                <XAxis dataKey="mois" tick={{ fill: "rgba(255,255,255,0.4)", fontSize: 11 }} axisLine={false} tickLine={false}/>
                <YAxis tick={{ fill: "rgba(255,255,255,0.4)", fontSize: 11 }} axisLine={false} tickLine={false} allowDecimals={false}/>
                <Tooltip content={<CustomTooltip />}/>
                <Area type="monotone" dataKey="leads" name="Leads" stroke={ORANGE} strokeWidth={2} fill="url(#grad-leads)"/>
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Donut — 1/3 */}
        <div className="rounded-2xl border border-white/10 bg-white/5 p-6">
          <p className="mb-1 text-sm font-semibold text-white">Répartition par pôle</p>
          <p className="mb-4 text-xs text-white/40">En % du total</p>
          <div style={{ height: 220, minHeight: "300px" }}>
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie data={pieData} dataKey="value" nameKey="name" cx="50%" cy="45%" innerRadius={55} outerRadius={80} paddingAngle={3} stroke={NAVY} strokeWidth={2}>
                  {pieData.map((entry) => (
                    <Cell key={entry.name} fill={POLE_COLORS[entry.name] || ORANGE}/>
                  ))}
                </Pie>
                <Tooltip content={<CustomTooltip />}/>
                <Legend verticalAlign="bottom" iconType="circle" formatter={v => <span style={{ color: "rgba(255,255,255,0.7)", fontSize: 11 }}>{v}</span>}/>
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

      </div>

      {/* Bar chart */}
      <div className="rounded-2xl border border-white/10 bg-white/5 p-6">
        <p className="mb-1 text-sm font-semibold text-white">Leads par programme</p>
        <p className="mb-4 text-xs text-white/40">Top 6 programmes</p>
        <div style={{ height: 180, minHeight: "300px" }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={barData} margin={{ top: 4, right: 8, left: -20, bottom: 0 }} barSize={28}>
              <CartesianGrid stroke="rgba(255,255,255,0.06)" strokeDasharray="3 3" vertical={false}/>
              <XAxis dataKey="name" tick={{ fill: "rgba(255,255,255,0.5)", fontSize: 11 }} axisLine={false} tickLine={false}/>
              <YAxis tick={{ fill: "rgba(255,255,255,0.5)", fontSize: 11 }} axisLine={false} tickLine={false} allowDecimals={false}/>
              <Tooltip content={<CustomTooltip />} cursor={{ fill: "rgba(255,255,255,0.04)" }}/>
              <Bar dataKey="leads" name="Leads" radius={[6,6,0,0]}>
                {barData.map((_, i) => (
                  <Cell key={i} fill={i === 0 ? ORANGE : ORANGE_LIGHT} opacity={1 - i * 0.1}/>
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

    </div>
  );
}
