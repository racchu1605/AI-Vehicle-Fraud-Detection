import React from "react";
import { Download, X } from "lucide-react";
import { downloadProtectedFile } from "../services/api";
import { PlateChip, RegStatusBadge, StatusBadge } from "./StatusBadge";

export default function VerificationDetailModal({ record, onClose }) {
  if (!record) return null;

  const flags = record.fraud_flags || {};
  const flagLabels = [
    ["invalid_format", "Invalid Plate Format"],
    ["unknown_plate", "Unknown Registration"],
    ["duplicate_activity", "Duplicate Activity"],
    ["inactive_registration", "Inactive Registration"],
    ["detail_mismatch", "Vehicle Detail Mismatch"],
    ["low_ocr_confidence", "Low OCR Confidence"],
  ];

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" style={{ maxWidth: 820 }} onClick={(e) => e.stopPropagation()}>
        <div className="card-header" style={{ borderBottom: "1px solid var(--slate-200)", paddingBottom: 12 }}>
          <div>
            <div style={{ fontSize: "0.75rem", color: "var(--slate-500)", fontWeight: 600 }}>
              VERIFICATION CERTIFICATE &amp; AUDIT DETAILS
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 12, marginTop: 6, flexWrap: "wrap" }}>
              <PlateChip plate={record.final_plate} />
              <StatusBadge status={record.status} />
              <span className="mono" style={{ fontSize: "0.78rem", color: "var(--slate-600)" }}>
                {record.transaction_id}
              </span>
            </div>
          </div>
          <div style={{ display: "flex", gap: 8 }}>
            <button
              className="btn btn-primary btn-sm"
              onClick={() =>
                downloadProtectedFile(
                  `/api/reports/pdf/${record.transaction_id}`,
                  `verification_${record.transaction_id}.pdf`
                )
              }
            >
              <Download size={14} /> PDF Report
            </button>
            <button className="btn btn-outline btn-sm" onClick={onClose}>
              <X size={15} />
            </button>
          </div>
        </div>

        {(record.annotated_image_path || record.cropped_plate_path) && (
          <div className="grid-2" style={{ marginBottom: 16 }}>
            {record.annotated_image_path && (
              <div style={{ background: "var(--slate-100)", padding: 10, borderRadius: 8 }}>
                <div style={{ fontSize: "0.75rem", fontWeight: 700, marginBottom: 6 }}>
                  YOLOv8 / OpenCV Annotated Detection
                </div>
                <img
                  src={record.annotated_image_path}
                  alt="Annotated detection"
                  style={{ width: "100%", borderRadius: 6, maxHeight: 210, objectFit: "contain" }}
                />
              </div>
            )}
            {record.cropped_plate_path && (
              <div style={{ background: "var(--slate-100)", padding: 10, borderRadius: 8 }}>
                <div style={{ fontSize: "0.75rem", fontWeight: 700, marginBottom: 6 }}>
                  Cropped Number Plate Region
                </div>
                <img
                  src={record.cropped_plate_path}
                  alt="Cropped plate"
                  style={{ width: "100%", borderRadius: 6, maxHeight: 210, objectFit: "contain", background: "#fff" }}
                />
              </div>
            )}
          </div>
        )}

        <div className="grid-2" style={{ marginBottom: 16 }}>
          <div style={{ background: "var(--slate-50)", padding: 14, borderRadius: 8, border: "1px solid var(--slate-200)" }}>
            <div style={{ fontSize: "0.8rem", fontWeight: 700, color: "var(--navy-900)", marginBottom: 8 }}>
              Detection &amp; OCR Telemetry
            </div>
            <div style={{ fontSize: "0.82rem", display: "grid", gap: 5 }}>
              <div><strong>Detected OCR:</strong> <span className="mono">{record.detected_plate}</span></div>
              <div><strong>Corrected Plate:</strong> <span className="mono">{record.corrected_plate || "N/A"}</span></div>
              <div><strong>OCR Confidence:</strong> {(record.ocr_confidence * 100).toFixed(1)}%</div>
              <div><strong>AI Engine:</strong> {record.ai_engine}</div>
              <div><strong>OCR Engine:</strong> {record.ocr_engine}</div>
              <div><strong>Checkpoint:</strong> {record.checkpoint_name}</div>
              <div><strong>Timestamp:</strong> <span className="mono" style={{ fontSize: "0.75rem" }}>{record.created_at}</span></div>
            </div>
          </div>

          <div style={{ background: "var(--slate-50)", padding: 14, borderRadius: 8, border: "1px solid var(--slate-200)" }}>
            <div style={{ fontSize: "0.8rem", fontWeight: 700, color: "var(--navy-900)", marginBottom: 8 }}>
              Local Sample Vehicle Record
            </div>
            {record.matched_vehicle ? (
              <div style={{ fontSize: "0.82rem", display: "grid", gap: 5 }}>
                <div>
                  <strong>Vehicle:</strong> {record.matched_vehicle.manufacturer} {record.matched_vehicle.vehicle_model}
                </div>
                <div>
                  <strong>Type / Fuel:</strong> {record.matched_vehicle.vehicle_type} &middot; {record.matched_vehicle.fuel_type}
                </div>
                <div><strong>Colour:</strong> {record.matched_vehicle.colour}</div>
                <div>
                  <strong>Registry Status:</strong>{" "}
                  <RegStatusBadge status={record.matched_vehicle.registration_status} />
                </div>
                <div><strong>Sample RTO:</strong> {record.matched_vehicle.rto_location}</div>
              </div>
            ) : (
              <div style={{ fontSize: "0.82rem", color: "var(--slate-500)" }}>
                No matching vehicle found in local fictional SQLite database.
              </div>
            )}
          </div>
        </div>

        <div style={{ marginBottom: 14 }}>
          <div style={{ fontSize: "0.8rem", fontWeight: 700, marginBottom: 6 }}>
            AI Fraud Rule Signals
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
            {flagLabels.map(([k, label]) => (
              <span
                key={k}
                className={flags[k] ? "badge badge-fraud" : "badge badge-verified"}
                style={{ fontSize: "0.72rem" }}
              >
                {label}: {flags[k] ? "TRIGGERED" : "PASS"}
              </span>
            ))}
          </div>
        </div>

        <div style={{ marginBottom: 14 }}>
          <div style={{ fontSize: "0.8rem", fontWeight: 700, marginBottom: 6 }}>
            Classification Reasoning
          </div>
          <ul style={{ paddingLeft: 18, fontSize: "0.84rem", color: "var(--slate-700)", display: "grid", gap: 4 }}>
            {(record.reasons || []).map((r, i) => (
              <li key={i}>{r}</li>
            ))}
          </ul>
        </div>

        <div className="card-navy" style={{ padding: 12 }}>
          <div style={{ fontSize: "0.74rem", color: "#93c5fd", fontWeight: 700 }}>
            BLOCKCHAIN LEDGER PROOF (BLOCK #{record.block_index ?? "N/A"})
          </div>
          <div className="mono" style={{ fontSize: "0.74rem", wordBreak: "break-all", marginTop: 4 }}>
            SHA-256: {record.block_hash || "N/A"}
          </div>
        </div>
      </div>
    </div>
  );
}
