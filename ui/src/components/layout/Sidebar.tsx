import { motion } from "framer-motion";
import {
  Braces,
  Cpu,
  FlaskConical,
  LayoutDashboard,
  ScanSearch,
  ShieldCheck,
  X
} from "lucide-react";
import type { NavSection } from "../../types/api";

interface SidebarProps {
  activeSection: NavSection;
  onSelect: (section: NavSection) => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
  hasAnalysis: boolean;
  zipMatrixBadge?: string;
  testsBadge?: string;
  projectType?: string | null;
}

const NAV_ITEMS: Array<{
  id: NavSection;
  label: string;
  icon: typeof LayoutDashboard;
}> = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "scanner", label: "Scan & Upload", icon: ScanSearch },
  { id: "analysis", label: "Analysis Report", icon: Cpu },
  { id: "zip-matrix", label: "ZIP Security Matrix", icon: ShieldCheck },
  { id: "tests", label: "Regression Suite", icon: FlaskConical },
  { id: "json", label: "Detection JSON", icon: Braces }
];

export function Sidebar({
  activeSection,
  onSelect,
  mobileOpen,
  onCloseMobile,
  hasAnalysis,
  zipMatrixBadge = "15",
  testsBadge = "33",
  projectType
}: SidebarProps) {
  return (
    <>
      {mobileOpen ? (
        <div
          className="sidebar-backdrop"
          aria-hidden="true"
          onClick={onCloseMobile}
        />
      ) : null}

      <aside
        className={`sidebar ${mobileOpen ? "open" : ""}`}
        aria-label="Primary navigation"
      >
        <div className="sidebar-brand">
          <div className="brand-mark" aria-hidden="true">
            <Cpu size={20} />
          </div>
          <div style={{ flex: 1, minWidth: 0 }}>
            <div style={{ fontWeight: 700, fontSize: 14.5, letterSpacing: "-0.01em" }}>
              Universal AI
            </div>
            <div style={{ fontSize: 11.5, color: "var(--text-muted)" }}>
              Modules 04 &amp; 12
            </div>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-icon mobile-menu-btn"
            aria-label="Close navigation menu"
            onClick={onCloseMobile}
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>

        <nav className="nav-list" aria-label="Workspace views">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive = activeSection === item.id;
            const badgeText =
              item.id === "zip-matrix"
                ? zipMatrixBadge
                : item.id === "tests"
                  ? testsBadge
                  : null;

            return (
              <motion.button
                key={item.id}
                type="button"
                whileHover={{ x: 2 }}
                whileTap={{ scale: 0.99 }}
                className={`nav-btn ${isActive ? "active" : ""}`}
                aria-current={isActive ? "page" : undefined}
                onClick={() => {
                  onSelect(item.id);
                  onCloseMobile();
                }}
              >
                <Icon
                  size={17}
                  aria-hidden="true"
                  style={{ color: isActive ? "var(--accent-cyan)" : "currentColor" }}
                />
                <span style={{ flex: 1 }}>{item.label}</span>
                {item.id === "analysis" && hasAnalysis ? (
                  <span className="badge badge-ok" style={{ fontSize: 10.5, padding: "1px 7px" }}>
                    {projectType ?? "Ready"}
                  </span>
                ) : null}
                {item.id === "json" && hasAnalysis ? (
                  <span className="badge badge-info" style={{ fontSize: 10.5, padding: "1px 7px" }}>
                    JSON
                  </span>
                ) : null}
                {badgeText ? (
                  <span className="badge tabular-nums" style={{ fontSize: 10.5, padding: "1px 7px" }}>
                    {badgeText}
                  </span>
                ) : null}
                {isActive ? (
                  <motion.span
                    layoutId="activeNavDot"
                    className="pulse-dot"
                    style={{ color: "var(--accent-cyan)", width: 6, height: 6 }}
                  />
                ) : null}
              </motion.button>
            );
          })}
        </nav>

        <div
          style={{
            borderTop: "1px solid var(--border-subtle)",
            paddingTop: 12,
            fontSize: 12,
            color: "var(--text-muted)"
          }}
        >
          <div style={{ fontWeight: 600, color: "var(--text-secondary)", marginBottom: 4 }}>
            Naga Laxmi Scope
          </div>
          <div>
            Safe scanning, stack detection, ZIP validation &amp; QA. (Laxmi backend &amp; Leela UI
            remain separate team modules.)
          </div>
        </div>
      </aside>
    </>
  );
}
