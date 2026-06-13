import { useState } from "react";
import {
  BarChart3,
  KanbanSquare,
  LayoutDashboard,
  Megaphone,
  MessageSquare,
  Settings,
  X,
  Menu,
} from "lucide-react";

const NAV_GROUPS = [
  {
    section: "ESPACE OPÉRATIONNEL",
    items: [
      { id: "operationnel", label: "Gestion des leads", Icon: KanbanSquare },
    ],
  },
  {
    section: "STATIONIA ANALYTICS",
    items: [
      { id: "vue-generale", label: "Vue générale", Icon: LayoutDashboard },
      { id: "chatbot",      label: "Chatbot",       Icon: MessageSquare   },
      { id: "campagnes",    label: "Campagnes",      Icon: Megaphone       },
      { id: "powerbi",      label: "Power BI",       Icon: BarChart3       },
    ],
  },
];

const ALL_NAV_ITEMS = NAV_GROUPS.flatMap((g) => g.items);

function NavItem({ id, label, Icon, active, onClick }) {
  return (
    <button
      type="button"
      onClick={() => onClick(id)}
      className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm transition-colors text-left"
      style={{
        background:      active ? "rgba(243,156,18,0.10)" : "transparent",
        color:           active ? "var(--db-accent)"      : "var(--db-text-muted)",
        borderLeft:      active ? "2px solid var(--db-accent)" : "2px solid transparent",
        fontWeight:      active ? 600 : 400,
      }}
    >
      <Icon size={15} style={{ flexShrink: 0 }} />
      <span className="truncate">{label}</span>
    </button>
  );
}

function SidebarContent({ activeTab, onTabChange, onClose }) {
  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div
        className="flex items-center justify-between px-4 pt-5 pb-4"
        style={{ borderBottom: "1px solid var(--db-border)" }}
      >
        <div>
          <p className="font-bold text-sm leading-none mb-0.5" style={{ color: "var(--db-text)" }}>
            Station A
          </p>
          <p className="text-[11px] font-medium" style={{ color: "var(--db-text-hint)" }}>
            STATIONIA Analytics
          </p>
        </div>
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            className="p-1 rounded-lg"
            style={{ color: "var(--db-text-muted)" }}
          >
            <X size={18} />
          </button>
        )}
      </div>

      {/* Nav */}
      <nav className="flex-1 px-2 py-3 overflow-y-auto">
        {NAV_GROUPS.map(({ section, items }) => (
          <div key={section} className="mb-4">
            <p
              className="px-3 mb-1 text-[9px] font-bold uppercase tracking-widest"
              style={{ color: "var(--db-text-hint)" }}
            >
              {section}
            </p>
            <div className="space-y-0.5">
              {items.map(({ id, label, Icon }) => (
                <NavItem
                  key={id}
                  id={id}
                  label={label}
                  Icon={Icon}
                  active={activeTab === id}
                  onClick={(tid) => {
                    onTabChange(tid);
                    onClose?.();
                  }}
                />
              ))}
            </div>
          </div>
        ))}
      </nav>

      {/* Settings pinned bottom */}
      <div
        className="px-2 pb-4 pt-3"
        style={{ borderTop: "1px solid var(--db-border)" }}
      >
        <button
          type="button"
          className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm transition-colors"
          style={{ color: "var(--db-text-hint)" }}
        >
          <Settings size={15} />
          <span>Paramètres</span>
        </button>
      </div>
    </div>
  );
}

/**
 * Dark sidebar with mobile drawer + bottom-nav fallback.
 *
 * Props
 *   activeTab  – currently active tab id
 *   onTabChange – (id) => void
 */
export function Sidebar({ activeTab, onTabChange }) {
  const [drawerOpen, setDrawerOpen] = useState(false);

  return (
    <>
      {/* ── Desktop sidebar (fixed, 200 px) ─────────────────── */}
      <aside
        className="hidden md:flex flex-col fixed top-0 left-0 h-screen w-[200px] z-40"
        style={{
          background:  "var(--db-surface)",
          borderRight: "1px solid var(--db-border)",
        }}
      >
        <SidebarContent activeTab={activeTab} onTabChange={onTabChange} />
      </aside>

      {/* ── Mobile hamburger (top-left) ───────────────────────── */}
      <button
        type="button"
        onClick={() => setDrawerOpen(true)}
        className="md:hidden fixed top-3 left-3 z-50 p-2 rounded-lg"
        aria-label="Ouvrir le menu"
        style={{
          background:  "var(--db-surface)",
          border:      "1px solid var(--db-border)",
          color:       "var(--db-text)",
        }}
      >
        <Menu size={18} />
      </button>

      {/* ── Mobile drawer ────────────────────────────────────────*/}
      {drawerOpen && (
        <div className="md:hidden fixed inset-0 z-50">
          {/* Backdrop */}
          <div
            className="absolute inset-0 bg-black/60 backdrop-blur-[2px]"
            onClick={() => setDrawerOpen(false)}
          />
          {/* Panel */}
          <aside
            className="absolute top-0 left-0 h-full w-64"
            style={{
              background:  "var(--db-surface)",
              borderRight: "1px solid var(--db-border)",
            }}
          >
            <SidebarContent
              activeTab={activeTab}
              onTabChange={onTabChange}
              onClose={() => setDrawerOpen(false)}
            />
          </aside>
        </div>
      )}

      {/* ── Mobile bottom nav (< 768 px) ─────────────────────── */}
      <nav
        className="md:hidden fixed bottom-0 left-0 right-0 z-40 flex justify-around items-center h-14"
        style={{
          background: "var(--db-surface)",
          borderTop:  "1px solid var(--db-border)",
        }}
      >
        {ALL_NAV_ITEMS.map(({ id, label, Icon }) => {
          const active = activeTab === id;
          return (
            <button
              key={id}
              type="button"
              onClick={() => onTabChange(id)}
              className="flex flex-col items-center gap-0.5 px-2 py-1 min-w-0"
              style={{ color: active ? "var(--db-accent)" : "var(--db-text-hint)" }}
            >
              <Icon size={20} />
              <span className="text-[9px] font-medium truncate max-w-[48px]">
                {label.split(" ")[0]}
              </span>
            </button>
          );
        })}
      </nav>
    </>
  );
}
