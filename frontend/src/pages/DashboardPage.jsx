import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  Blocks,
  Camera,
  CheckCircle2,
  Eye,
  HelpCircle,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../services/api";
import { PlateChip, StatusBadge } from "../components/StatusBadge";
import VerificationDetailModal from "../components/VerificationDetailModal";

const STATUS_COLORS = {
  VERIFIED: "#059669",
  SUSPICIOUS: "#D97706",
  "FRAUD ALERT": "#DC2626",
  UNKNOWN: "#64748B",
  "MANUAL REVIEW": "#4F46E5",
};

export default function DashboardPage() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedRecord, setSelectedRecord] = useState(null);

  const loadStats = async () => {
    setLoading(true);
    try {
      const data = await api.getDashboardStats();
      setStats(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStats();
  }, []);

  if (loading && !stats) {
    return <div className="card">Loading smart traffic analytics...</div>;
  }

  const s = stats?.summary || {
    total_checked: 0,
    verified: 0,
    suspicious: 0,
    fraud_alerts: 0,
    unknown: 0,
    manual_review: 0,
    total_registered_vehicles: 0,
  };

  const kpis = [
    {
      label: "Total Vehicles Checked",
      value: s.total_checked,
      icon: ShieldCheck,
      bg: "#eff6ff",
      fg: "#1d4ed8",
      border: "#1e4278",
    },
    {
      label: "Verified Vehicles",
      value: s.verified,
      icon: CheckCircle2,
      bg: "#d1fae5",
      fg: "#059669",
      border: "#059669",
    },
    {
      label: "Suspicious Vehicles",
      value: s.suspicious,
      icon: AlertTriangle,
      bg: "#fef3c7",
      fg: "#d97706",
      border: "#d97706",
    },
    {
      label: "Fraud Alerts",
      value: s.fraud_alerts,
      icon: AlertOctagon,
      bg: "#fee2e2",
      fg: "#dc2626",
      border: "#dc2626",
    },
    {
      label: "Unknown Vehicles",
      value: s.unknown,
      icon: HelpCircle,
      bg: "#f1f5f9",
      fg: "#475569",
      border: "#64748b",
    },
    {
      label: "Manual Review Cases",
      value: s.manual_review,
      icon: Eye,
      bg: "#e0e7ff",
      fg: "#4f46e5",
      border: "#4f46e5",
    },
  ];

  const distribution = stats?.status_distribution || [];
  const timeline = stats?.timeline || [];

  return (
    <div style={{ display: "grid", gap: 20 }}>
      {/* Top Action Strip */}
      <div className="notice-banner" style={{ justifyContent: "space-between", flexWrap: "wrap" }}>
        <div>
          <strong>Software Simulation Notice:</strong> Powered by YOLOv8 + OpenCV + EasyOCR, local
          fictional SQLite dataset ({s.total_registered_vehicles} registered sample vehicles), and
          SHA-256 Blockchain Ledger. No hardware sensors or live VAHAN/RTO access.
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button className="btn btn-outline btn-sm" onClick={loadStats}>
            <RefreshCw size={14} /> Refresh
          </button>
          <Link to="/detection" className="btn btn-primary btn-sm">
            <Camera size={14} /> Scan Vehicle Image
          </Link>
        </div>
      </div>

      {/* 6 KPI Cards */}
      <div className="grid-kpi">
        {kpis.map((item) => {
          const Icon = item.icon;
          return (
            <div key={item.label} className="kpi-card" style={{ borderTopColor: item.border }}>
              <div>
                <div className="kpi-label">{item.label}</div>
                <div className="kpi-value">{item.value}</div>
              </div>
              <div className="kpi-icon" style={{ background: item.bg, color: item.fg }}>
                <Icon size={20} />
              </div>
            </div>
          );
        })}
      </div>

      {/* Charts Row */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Classification Distribution</div>
              <div className="card-subtitle">Breakdown across all 5 verification outcomes</div>
            </div>
          </div>
          <div style={{ height: 270 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={distribution} margin={{ top: 10, right: 16, left: -10, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#334155" }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#334155" }} />
                <Tooltip />
                <Bar dataKey="value" name="Vehicles" radius={[6, 6, 0, 0]}>
                  {distribution.map((entry) => (
                    <Cell key={entry.status} fill={STATUS_COLORS[entry.status] || "#1e4278"} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Traffic &amp; Fraud Trend Timeline</div>
              <div className="card-subtitle">Verified vs Flagged checks over time</div>
            </div>
          </div>
          <div style={{ height: 270 }}>
            {timeline.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={timeline} margin={{ top: 10, right: 16, left: -10, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="time" tick={{ fontSize: 11, fill: "#334155" }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#334155" }} />
                  <Tooltip />
                  <Legend />
                  <Area type="monotone" dataKey="verified" name="Verified" stroke="#059669" fill="#d1fae5" />
                  <Area type="monotone" dataKey="flagged" name="Suspicious/Fraud" stroke="#dc2626" fill="#fee2e2" />
                  <Area type="monotone" dataKey="manual_review" name="Manual Review" stroke="#4f46e5" fill="#e0e7ff" />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div
                style={{
                  height: "100%",
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  justifyContent: "center",
                  color: "var(--slate-500)",
                  fontSize: "0.86rem",
                }}
              >
                <p>No vehicle checks recorded yet.</p>
                <Link to="/detection" className="btn btn-primary btn-sm" style={{ marginTop: 10 }}>
                  Run First Vehicle Detection <ArrowRight size={14} />
                </Link>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Status Share + Active Fraud Alerts */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Status Proportion &amp; Blockchain Integrity</div>
              <div className="card-subtitle">Live SHA-256 ledger health &amp; outcome share</div>
            </div>
            <Link to="/blockchain" className="btn btn-outline btn-sm">
              <Blocks size={14} /> Explorer
            </Link>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, alignItems: "center" }}>
            <div style={{ height: 210 }}>
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={distribution.filter((d) => d.value > 0).length ? distribution.filter((d) => d.value > 0) : [{ name: "No Data", value: 1, status: "UNKNOWN" }]}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={45}
                    outerRadius={76}
                    paddingAngle={3}
                  >
                    {distribution.map((entry) => (
                      <Cell key={entry.status} fill={STATUS_COLORS[entry.status] || "#94a3b8"} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="card-navy">
              <div style={{ fontSize: "0.72rem", color: "#93c5fd", fontWeight: 700 }}>
                SHA-256 BLOCKCHAIN STATUS
              </div>
              <div style={{ fontSize: "1.25rem", fontWeight: 800, marginTop: 6 }}>
                {stats?.blockchain?.is_valid ? "CHAIN VERIFIED" : "TAMPER ALERT"}
              </div>
              <div style={{ fontSize: "0.82rem", color: "#cbd5e1", marginTop: 8 }}>
                Total Blocks: <strong>{stats?.blockchain?.total_blocks ?? 1}</strong>
              </div>
              <div style={{ fontSize: "0.82rem", color: "#cbd5e1" }}>
                Tampered Blocks: <strong>{stats?.blockchain?.tampered_count ?? 0}</strong>
              </div>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Active Fraud &amp; Suspicious Alerts</div>
              <div className="card-subtitle">Most recent high-priority anomalies</div>
            </div>
            <Link to="/fraud" className="btn btn-outline btn-sm">
              View All <ArrowRight size={14} />
            </Link>
          </div>
          {stats?.fraud_alerts?.length > 0 ? (
            <div style={{ display: "grid", gap: 10 }}>
              {stats.fraud_alerts.slice(0, 4).map((alert) => (
                <div
                  key={alert.transaction_id}
                  onClick={() => setSelectedRecord(alert)}
                  style={{
                    padding: "10px 12px",
                    borderRadius: 8,
                    border: "1px solid var(--slate-200)",
                    background: "var(--slate-50)",
                    cursor: "pointer",
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    gap: 10,
                  }}
                >
                  <div>
                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <PlateChip plate={alert.final_plate} />
                      <StatusBadge status={alert.status} />
                    </div>
                    <div style={{ fontSize: "0.78rem", color: "var(--slate-600)", marginTop: 5 }}>
                      {alert.reasons?.[0]}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div style={{ color: "var(--slate-500)", fontSize: "0.86rem", padding: "24px 0" }}>
              No fraud alerts or suspicious events recorded yet.
            </div>
          )}
        </div>
      </div>

      {/* Recent Verification History Table */}
      <div className="card">
        <div className="card-header">
          <div>
            <div className="card-title">Recent Vehicle Verification Activity</div>
            <div className="card-subtitle">Click any row to inspect visual evidence and blockchain proof</div>
          </div>
          <Link to="/reports" className="btn btn-outline btn-sm">
            Reports &amp; Export
          </Link>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Txn ID</th>
                <th>Registration</th>
                <th>Status</th>
                <th>OCR Conf.</th>
                <th>Checkpoint</th>
                <th>Block #</th>
                <th>Primary Reason</th>
              </tr>
            </thead>
            <tbody>
              {(stats?.recent_activity || []).length === 0 ? (
                <tr>
                  <td colSpan={7} style={{ textAlign: "center", color: "var(--slate-500)", padding: 24 }}>
                    No verification history yet. Upload a vehicle image in Vehicle Detection to get started.
                  </td>
                </tr>
              ) : (
                stats.recent_activity.map((item) => (
                  <tr
                    key={item.transaction_id}
                    style={{ cursor: "pointer" }}
                    onClick={() => setSelectedRecord(item)}
                  >
                    <td className="mono" style={{ fontSize: "0.78rem" }}>{item.transaction_id}</td>
                    <td><PlateChip plate={item.final_plate} /></td>
                    <td><StatusBadge status={item.status} /></td>
                    <td>{(item.ocr_confidence * 100).toFixed(1)}%</td>
                    <td style={{ fontSize: "0.8rem" }}>{item.checkpoint_name}</td>
                    <td className="mono">#{item.block_index ?? "-"}</td>
                    <td style={{ fontSize: "0.8rem", maxWidth: 320 }}>{item.reasons?.[0] || "-"}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      <VerificationDetailModal record={selectedRecord} onClose={() => setSelectedRecord(null)} />
    </div>
  );
}
