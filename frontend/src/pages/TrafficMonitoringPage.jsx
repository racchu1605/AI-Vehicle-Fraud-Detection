import React, { useEffect, useState } from "react";
import { Activity, MapPin, RefreshCw } from "lucide-react";
import { api } from "../services/api";
import { PlateChip, StatusBadge } from "../components/StatusBadge";
import VerificationDetailModal from "../components/VerificationDetailModal";

export default function TrafficMonitoringPage() {
  const [data, setData] = useState(null);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [selectedRecord, setSelectedRecord] = useState(null);

  const loadFeed = async () => {
    try {
      const res = await api.getMonitoringLive();
      setData(res);
    } catch {
      // ignore transient error
    }
  };

  useEffect(() => {
    loadFeed();
  }, []);

  useEffect(() => {
    if (!autoRefresh) return;
    const id = setInterval(loadFeed, 6000);
    return () => clearInterval(id);
  }, [autoRefresh]);

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div className="card-navy" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <div>
          <div style={{ fontSize: "0.74rem", color: "#93c5fd", fontWeight: 700, textTransform: "uppercase" }}>
            100% Software-Simulated Traffic Checkpoint Stream
          </div>
          <div style={{ fontSize: "1.15rem", fontWeight: 800, marginTop: 4 }}>
            Active Zone: {data?.active_checkpoint || "NH-48 Electronic City Toll Plaza (Sim-01)"}
          </div>
        </div>
        <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
          <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: "0.82rem", cursor: "pointer" }}>
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(e) => setAutoRefresh(e.target.checked)}
            />
            Auto-refresh (6s)
          </label>
          <button className="btn btn-accent btn-sm" onClick={loadFeed}>
            <RefreshCw size={14} /> Refresh Feed
          </button>
        </div>
      </div>

      {/* Checkpoint Cards */}
      <div className="grid-3">
        {(data?.checkpoints || []).length === 0 ? (
          <div className="card" style={{ gridColumn: "1 / -1", color: "var(--slate-500)" }}>
            No checkpoint traffic logged yet. Run vehicle detections or verifications to populate checkpoint telemetry.
          </div>
        ) : (
          data.checkpoints.map((cp) => (
            <div key={cp.checkpoint_name} className="card">
              <div style={{ display: "flex", alignItems: "center", gap: 8, color: "var(--navy-900)", fontWeight: 700, fontSize: "0.88rem" }}>
                <MapPin size={16} color="#3b82f6" />
                {cp.checkpoint_name}
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", marginTop: 14, fontSize: "0.82rem" }}>
                <span>Total Scans: <strong>{cp.total}</strong></span>
                <span style={{ color: "var(--emerald-600)" }}>Verified: <strong>{cp.verified}</strong></span>
                <span style={{ color: "var(--red-600)" }}>Flagged: <strong>{cp.flagged}</strong></span>
              </div>
            </div>
          ))
        )}
      </div>

      {/* Live Stream Table */}
      <div className="card">
        <div className="card-header">
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <Activity size={18} color="#3b82f6" />
            <div>
              <div className="card-title">Live Simulated Vehicle Event Stream</div>
              <div className="card-subtitle">Real-time SQLite checkpoint activity &amp; blockchain confirmation</div>
            </div>
          </div>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Time (UTC)</th>
                <th>Checkpoint</th>
                <th>Registration</th>
                <th>Status</th>
                <th>AI / OCR</th>
                <th>Block #</th>
              </tr>
            </thead>
            <tbody>
              {(data?.feed || []).length === 0 ? (
                <tr>
                  <td colSpan={6} style={{ textAlign: "center", padding: 24, color: "var(--slate-500)" }}>
                    Waiting for simulated traffic scans...
                  </td>
                </tr>
              ) : (
                data.feed.map((item) => (
                  <tr
                    key={item.transaction_id}
                    style={{ cursor: "pointer" }}
                    onClick={() => setSelectedRecord(item)}
                  >
                    <td className="mono" style={{ fontSize: "0.75rem" }}>
                      {item.created_at?.replace("T", " ").slice(0, 19)}
                    </td>
                    <td style={{ fontSize: "0.82rem" }}>{item.checkpoint_name}</td>
                    <td><PlateChip plate={item.final_plate} /></td>
                    <td><StatusBadge status={item.status} /></td>
                    <td style={{ fontSize: "0.76rem", color: "var(--slate-600)" }}>
                      {item.ai_engine} ({(item.ocr_confidence * 100).toFixed(0)}%)
                    </td>
                    <td className="mono">#{item.block_index ?? "-"}</td>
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
