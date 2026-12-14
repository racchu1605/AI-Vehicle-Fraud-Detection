import React, { useEffect, useState } from "react";
import { Download, Eye, FileSpreadsheet, FileText, Search } from "lucide-react";
import { api, downloadProtectedFile } from "../services/api";
import { PlateChip, StatusBadge } from "../components/StatusBadge";
import VerificationDetailModal from "../components/VerificationDetailModal";

export default function ReportsPage() {
  const [items, setItems] = useState([]);
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [selectedRecord, setSelectedRecord] = useState(null);

  const loadRecords = async () => {
    setLoading(true);
    try {
      const res = await api.getVerifications({
        status: statusFilter === "ALL" ? undefined : statusFilter,
        search: search || undefined,
        limit: 200,
      });
      setItems(res.items || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRecords();
  }, [statusFilter]);

  const filterParam = statusFilter === "ALL" ? "" : `?status=${encodeURIComponent(statusFilter)}`;

  return (
    <div style={{ display: "grid", gap: 20 }}>
      {/* Export Controls */}
      <div className="card-navy" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 14 }}>
        <div>
          <div style={{ fontSize: "0.75rem", color: "#93c5fd", fontWeight: 700, textTransform: "uppercase" }}>
            Audit &amp; Compliance Exports
          </div>
          <div style={{ fontSize: "1.15rem", fontWeight: 800, marginTop: 4 }}>
            Generate PDF Certificates, Summary Audit PDFs &amp; CSV Datasets
          </div>
        </div>

        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <button
            className="btn btn-accent"
            onClick={() =>
              downloadProtectedFile(
                `/api/reports/pdf/summary${filterParam}`,
                "smart_traffic_audit_summary.pdf"
              )
            }
          >
            <FileText size={15} /> Export Summary PDF
          </button>
          <button
            className="btn btn-outline"
            style={{ background: "#ffffff" }}
            onClick={() =>
              downloadProtectedFile(
                `/api/reports/csv${filterParam}`,
                "traffic_verification_records.csv"
              )
            }
          >
            <FileSpreadsheet size={15} /> Export CSV Records
          </button>
        </div>
      </div>

      {/* Records Table */}
      <div className="card">
        <div className="card-header" style={{ flexWrap: "wrap" }}>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              loadRecords();
            }}
            style={{ display: "flex", gap: 8, flex: 1, minWidth: 240, maxWidth: 480 }}
          >
            <input
              className="input"
              placeholder="Search plate, transaction ID, checkpoint..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <button type="submit" className="btn btn-outline">
              <Search size={15} /> Search
            </button>
          </form>

          <select
            className="select"
            style={{ width: 185 }}
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="ALL">All Classifications</option>
            <option value="VERIFIED">VERIFIED</option>
            <option value="SUSPICIOUS">SUSPICIOUS</option>
            <option value="FRAUD ALERT">FRAUD ALERT</option>
            <option value="UNKNOWN">UNKNOWN</option>
            <option value="MANUAL REVIEW">MANUAL REVIEW</option>
          </select>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Txn ID</th>
                <th>Registration</th>
                <th>Status</th>
                <th>OCR Conf.</th>
                <th>Block #</th>
                <th>Timestamp (UTC)</th>
                <th>Individual Report</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={7} style={{ textAlign: "center", padding: 24 }}>Loading verification records...</td>
                </tr>
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={7} style={{ textAlign: "center", padding: 24, color: "var(--slate-500)" }}>
                    No verification records available yet.
                  </td>
                </tr>
              ) : (
                items.map((item) => (
                  <tr key={item.transaction_id}>
                    <td className="mono" style={{ fontSize: "0.78rem" }}>{item.transaction_id}</td>
                    <td><PlateChip plate={item.final_plate} /></td>
                    <td><StatusBadge status={item.status} /></td>
                    <td>{(item.ocr_confidence * 100).toFixed(1)}%</td>
                    <td className="mono">#{item.block_index ?? "-"}</td>
                    <td className="mono" style={{ fontSize: "0.74rem" }}>
                      {item.created_at?.replace("T", " ").slice(0, 19)}
                    </td>
                    <td>
                      <div style={{ display: "flex", gap: 6 }}>
                        <button
                          className="btn btn-outline btn-sm"
                          onClick={() => setSelectedRecord(item)}
                        >
                          <Eye size={13} /> View
                        </button>
                        <button
                          className="btn btn-primary btn-sm"
                          onClick={() =>
                            downloadProtectedFile(
                              `/api/reports/pdf/${item.transaction_id}`,
                              `verification_${item.transaction_id}.pdf`
                            )
                          }
                        >
                          <Download size={13} /> PDF
                        </button>
                      </div>
                    </td>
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
