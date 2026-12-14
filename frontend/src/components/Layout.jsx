import React, { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import {
  Activity,
  Blocks,
  Camera,
  Database,
  FileBarChart2,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  ShieldAlert,
  ShieldCheck,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";

const NAV_GROUPS = [
  {
    label: "Command Center",
    items: [
      { to: "/", label: "Dashboard", icon: LayoutDashboard },
      { to: "/monitoring", label: "Traffic Monitoring", icon: Activity },
    ],
  },
  {
    label: "AI & Verification",
    items: [
      { to: "/detection", label: "Vehicle Detection", icon: Camera },
      { to: "/verification", label: "Vehicle Verification", icon: ShieldCheck },
      { to: "/fraud", label: "Fraud Detection", icon: ShieldAlert },
    ],
  },
  {
    label: "Registry & Ledger",
    items: [
      { to: "/records", label: "Vehicle Records", icon: Database },
      { to: "/blockchain", label: "Blockchain Explorer", icon: Blocks },
    ],
  },
  {
    label: "Governance",
    items: [
      { to: "/reports", label: "Reports & Exports", icon: FileBarChart2 },
      { to: "/settings", label: "Settings", icon: Settings },
    ],
  },
];

const PAGE_TITLES = {
  "/": "Smart Traffic Management Dashboard",
  "/detection": "AI Vehicle Number Plate Detection (YOLOv8 + OpenCV + EasyOCR)",
  "/verification": "Indian Vehicle Registration Verification",
  "/fraud": "AI Fraud Detection & Anomaly Triage",
  "/records": "Local Indian Vehicle Registration Records (Sample SQLite)",
  "/monitoring": "Software-Simulated Smart Traffic Monitoring",
  "/blockchain": "SHA-256 Hash-Linked Blockchain Explorer",
  "/reports": "Verification Reports & Audit Exports",
  "/settings": "System Thresholds, AI Engine & Security Settings",
};

export default function Layout() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [chainHealth, setChainHealth] = useState({ is_valid: true, total_blocks: 1 });

  useEffect(() => {
    api
      .verifyBlockchain()
      .then((res) => setChainHealth(res))
      .catch(() => {});
  }, [location.pathname]);

  const pageTitle = PAGE_TITLES[location.pathname] || "Smart Traffic ANPR System";

  return (
    <div className="app-shell">
      <aside className={`sidebar ${sidebarOpen ? "open" : ""}`}>
        <div className="sidebar-brand">
          <div className="brand-icon">
            <ShieldCheck size={22} strokeWidth={2.4} />
          </div>
          <div>
            <div className="brand-title">ANPR Guard</div>
            <div className="brand-subtitle">Traffic &amp; Blockchain AI</div>
          </div>
        </div>

        <nav className="sidebar-nav">
          {NAV_GROUPS.map((group) => (
            <div key={group.label}>
              <div className="nav-section-label">{group.label}</div>
              {group.items.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.to === "/"}
                    onClick={() => setSidebarOpen(false)}
                    className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
                  >
                    <Icon size={17} />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </div>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div style={{ color: "#e2e8f0", fontWeight: 600, marginBottom: 4 }}>
            100% Software Prototype
          </div>
          <div>No Hardware / No Live VAHAN</div>
          <button
            onClick={logout}
            className="btn btn-outline btn-sm"
            style={{
              width: "100%",
              marginTop: 12,
              background: "rgba(255,255,255,0.08)",
              color: "#ffffff",
              borderColor: "rgba(255,255,255,0.18)",
            }}
          >
            <LogOut size={14} />
            Sign Out
          </button>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="mobile-menu-btn"
              onClick={() => setSidebarOpen((v) => !v)}
              aria-label="Toggle navigation"
            >
              {sidebarOpen ? <X size={18} /> : <Menu size={18} />}
            </button>
            <div>
              <h1 style={{ fontSize: "1.05rem", fontWeight: 700, color: "var(--navy-900)" }}>
                {pageTitle}
              </h1>
            </div>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
            <NavLink
              to="/blockchain"
              className={chainHealth.is_valid ? "badge badge-verified" : "badge badge-fraud"}
              style={{ textDecoration: "none" }}
            >
              <Blocks size={13} />
              {chainHealth.is_valid
                ? `Chain Valid (${chainHealth.total_blocks} blocks)`
                : "TAMPER DETECTED"}
            </NavLink>
            <div style={{ textAlign: "right", lineHeight: 1.2 }}>
              <div style={{ fontSize: "0.84rem", fontWeight: 700, color: "var(--navy-900)" }}>
                {user?.full_name || "Admin"}
              </div>
              <div style={{ fontSize: "0.72rem", color: "var(--slate-500)" }}>
                @{user?.username} &middot; {user?.role}
              </div>
            </div>
          </div>
        </header>

        <main className="page-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
