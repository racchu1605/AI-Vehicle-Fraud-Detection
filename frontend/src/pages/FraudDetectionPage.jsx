import React, { useEffect, useState } from "react";
import { CheckCircle, Edit3, Eye, ShieldAlert } from "lucide-react";
import { api } from "../services/api";
import { PlateChip, StatusBadge } from "../components/StatusBadge";
import VerificationDetailModal from "../components/VerificationDetailModal";

const FILTERS = ["ALL", "FRAUD ALERT", "SUSPICIOUS", "MANUAL REVIEW", "UNKNOWN", "VERIFIED"];

export default function FraudDetectionPage() {
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedRecord, setSelectedRecord] = useState(null);
  const [editingTxn, setEditingTxn] = useState(null);
  const [correctedPlate, setCorrectedPlate] = useState("");
  const [saving, setSaving] = useState(false);

  const loadData = async (filter = statusFilter) => {
    setLoading(true);
    try {
      const res = await api.getVerifications({
        status: filter === "ALL" ? undefined : filter,
        limit: 150,
      });
      setItems(res.items || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData(statusFilter);
  }, [statusFilter]);

  const handleResolveManual = async (e) => {
    e.preventDefault();
    if (!editingTxn || !correctedPlate.trim()) return;
    setSaving(true);
    try {
      await api.correctOcr(editingTxn.transaction_id, { corrected_plate: correctedPlate });
      setEditingTxn(null);
      setCorrectedPlate("");
      await loadData(statusFilter);
    } finally {
      setSaving(false);
    }
  };

  const flagNames = [
    ["invalid_format", "Invalid Format"],
    ["unknown_plate", "Unknown Plate"],
    ["duplicate_activity", "Duplicate Activity"],
    ["inactive_registration", "Inactive Reg."],
    ["detail_mismatch", "Detail Mismatch"],
    ["low_ocr_confidence", "Low OCR Conf."],
  ];

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div className="notice-banner">
        <ShieldAlert size={18} color="#2563eb" />
        <div>
          <strong>AI Fraud Detection Policy:</strong> Evaluates 6 independent rules (syntax, unknown
          plate, cross-checkpoint duplicate activity, inactive registration, vehicle detail mismatch,
          and OCR confidence). Uncertain OCR is strictly routed to <strong>MANUAL REVIEW</strong> and
          never classified as fraud automatically.
        </div>
      </div>

      <div className="card">
        <div className="card-header" style={{ flexWrap: "wrap" }}>
          <div>
            <div className="card-title">Fraud &amp; Anomaly Triage Queue</div>
            <div className="card-subtitle">Filter by classification outcome or resolve Manual Review cases</div>
          </div>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
            {FILTERS.map((f) => (
              <button
                key={f}
                className={`btn btn-sm ${statusFilter === f ? "btn-primary" : "btn-outline"}`}
                onClick={() => setStatusFilter(f)}
              >
                {f}
              </button>
            ))}
          </div>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Transaction</th>
                <th>Plate</th>
                <th>Classification</th>
                <th>Triggered Fraud Signals</th>
                <th>Reasoning</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={6} style={{ textAlign: "center", padding: 24 }}>Loading records...</td>
                </tr>
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={6} style={{ textAlign: "center", padding: 24, color: "var(--slate-500)" }}>
                    No records match the selected filter.
                  </td>
                </tr>
              ) : (
                items.map((item) => {
                  const triggered = flagNames.filter(([k]) => item.fraud_flags?.[k]);
                  return (
                    <tr key={item.transaction_id}>
                      <td>
                        <div className="mono" style={{ fontSize: "0.78rem", fontWeight: 600 }}>
                          {item.transaction_id}
                        </div>
                        <div style={{ fontSize: "0.72rem", color: "var(--slate-500)" }}>
                          OCR: {(item.ocr_confidence * 100).toFixed(1)}%
                        </div>
                      </td>
                      <td><PlateChip plate={item.final_plate} /></td>
                      <td><StatusBadge status={item.status} /></td>
                      <td>
                        {triggered.length === 0 ? (
                          <span className="badge badge-verified">None</span>
                        ) : (
                          <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                            {triggered.map(([k, label]) => (
                              <span
                                key={k}
                                className={k === "low_ocr_confidence" ? "badge badge-manual" : "badge badge-fraud"}
                                style={{ fontSize: "0.7rem" }}
                              >
                                {label}
                              </span>
                            ))}
                          </div>
                        )}
                      </td>
                      <td style={{ fontSize: "0.8rem", maxWidth: 340 }}>
                        {(item.reasons || []).map((r, i) => (
                          <div key={i} style={{ marginBottom: 2 }}>{r}</div>
                        ))}
                      </td>
                      <td>
                        <div style={{ display: "flex", gap: 6 }}>
                          <button
                            className="btn btn-outline btn-sm"
                            onClick={() => setSelectedRecord(item)}
                          >
                            <Eye size={13} /> Inspect
                          </button>
                          <button
                            className="btn btn-accent btn-sm"
                            onClick={() => {
                              setEditingTxn(item);
                              setCorrectedPlate(item.final_plate === "UNREADABLE" ? "" : item.final_plate);
                            }}
                          >
                            <Edit3 size={13} /> Review
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {editingTxn && (
        <div className="modal-backdrop" onClick={() => setEditingTxn(null)}>
          <div className="modal-card" style={{ maxWidth: 460 }} onClick={(e) => e.stopPropagation()}>
            <div className="card-header">
              <div className="card-title">Manual Review &amp; OCR Correction</div>
            </div>
            <p style={{ fontSize: "0.84rem", color: "var(--slate-600)", marginBottom: 14 }}>
              Enter the verified Indian registration number for{" "}
              <span className="mono">{editingTxn.transaction_id}</span>. Re-verification will
              commit a new immutable block to the SHA-256 ledger.
            </p>
            <form onSubmit={handleResolveManual}>
              <div className="form-group">
                <label className="form-label">Corrected Registration Number</label>
                <input
                  className="input mono"
                  value={correctedPlate}
                  onChange={(e) => setCorrectedPlate(e.target.value.toUpperCase())}
                  placeholder="e.g. DL04CA9012"
                  required
                />
              </div>
              <div style={{ display: "flex", gap: 8, justifyContent: "flex-end" }}>
                <button type="button" className="btn btn-outline" onClick={() => setEditingTxn(null)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={saving}>
                  <CheckCircle size={14} /> {saving ? "Saving..." : "Confirm & Re-Verify"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <VerificationDetailModal record={selectedRecord} onClose={() => setSelectedRecord(null)} />
    </div>
  );
}
