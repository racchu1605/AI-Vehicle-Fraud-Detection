import React, { useState } from "react";
import { Download, Search, ShieldCheck } from "lucide-react";
import { api, downloadProtectedFile } from "../services/api";
import { PlateChip, RegStatusBadge, StatusBadge } from "../components/StatusBadge";

const QUICK_PLATES = [
  { plate: "KA01AB1234", label: "Active Honda City" },
  { plate: "KA05MN7788", label: "Suspended Mahindra XUV700" },
  { plate: "GJ01KL8899", label: "Expired Toyota Innova" },
  { plate: "UP16PQ2468", label: "Blacklisted Maruti Van" },
  { plate: "23BH4512AA", label: "Active Bharat Series SUV" },
  { plate: "KA09ZZ9999", label: "Unknown Valid Format" },
  { plate: "XX99ZZ0000", label: "Invalid State Code" },
];

export default function VehicleVerificationPage() {
  const [plate, setPlate] = useState("KA01AB1234");
  const [checkpoint, setCheckpoint] = useState("NH-48 Electronic City Toll Plaza (Sim-01)");
  const [obsType, setObsType] = useState("");
  const [obsColour, setObsColour] = useState("");
  const [obsMake, setObsMake] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const handleVerify = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const data = await api.manualVerify({
        registration_number: plate,
        checkpoint_name: checkpoint,
        observed_vehicle_type: obsType || null,
        observed_colour: obsColour || null,
        observed_manufacturer: obsMake || null,
      });
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div className="notice-banner">
        <strong>Local Registry Verification:</strong> Validates Indian number plate syntax (State RTO
        &amp; Bharat Series) and cross-checks against the local fictional SQLite dataset, logging every
        verification to the SHA-256 blockchain.
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Verify Vehicle Registration Number</div>
              <div className="card-subtitle">Test format validation, DB lookup, and vehicle mismatch rules</div>
            </div>
          </div>

          <form onSubmit={handleVerify}>
            <div className="form-group">
              <label className="form-label">Indian Registration Number</label>
              <input
                className="input mono"
                value={plate}
                onChange={(e) => setPlate(e.target.value.toUpperCase())}
                placeholder="e.g. KA01AB1234 or 23BH4512AA"
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label">Checkpoint / Zone</label>
              <select className="select" value={checkpoint} onChange={(e) => setCheckpoint(e.target.value)}>
                <option value="NH-48 Electronic City Toll Plaza (Sim-01)">NH-48 Electronic City Toll Plaza (Sim-01)</option>
                <option value="Mumbai-Pune Expressway Khalapur Gate (Sim-02)">Mumbai-Pune Expressway Khalapur Gate (Sim-02)</option>
                <option value="Delhi DND Flyway Sector-15 Checkpoint (Sim-03)">Delhi DND Flyway Sector-15 Checkpoint (Sim-03)</option>
                <option value="Hyderabad ORR Gachibowli Junction (Sim-04)">Hyderabad ORR Gachibowli Junction (Sim-04)</option>
              </select>
            </div>

            <div className="grid-3">
              <div className="form-group">
                <label className="form-label">Observed Vehicle Type</label>
                <select className="select" value={obsType} onChange={(e) => setObsType(e.target.value)}>
                  <option value="">Not specified</option>
                  <option value="Car">Car</option>
                  <option value="SUV">SUV</option>
                  <option value="Motorcycle">Motorcycle</option>
                  <option value="Truck">Truck</option>
                  <option value="Van">Van</option>
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">Observed Colour</label>
                <input
                  className="input"
                  value={obsColour}
                  onChange={(e) => setObsColour(e.target.value)}
                  placeholder="e.g. White"
                />
              </div>
              <div className="form-group">
                <label className="form-label">Observed Make</label>
                <input
                  className="input"
                  value={obsMake}
                  onChange={(e) => setObsMake(e.target.value)}
                  placeholder="e.g. Honda"
                />
              </div>
            </div>

            {error && <div className="alert-danger" style={{ marginBottom: 12 }}>{error}</div>}

            <button type="submit" className="btn btn-primary" style={{ width: "100%" }} disabled={loading}>
              <Search size={15} />
              {loading ? "Verifying & Hashing Block..." : "Verify Registration & Record on Blockchain"}
            </button>
          </form>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Quick Test Presets</div>
              <div className="card-subtitle">Click a preset registration to populate and test</div>
            </div>
          </div>

          <div style={{ display: "grid", gap: 8 }}>
            {QUICK_PLATES.map((q) => (
              <button
                key={q.plate}
                type="button"
                onClick={() => setPlate(q.plate)}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  padding: "10px 12px",
                  borderRadius: 8,
                  border: "1px solid var(--slate-200)",
                  background: plate === q.plate ? "#eff6ff" : "var(--slate-50)",
                  cursor: "pointer",
                  textAlign: "left",
                }}
              >
                <PlateChip plate={q.plate} />
                <span style={{ fontSize: "0.8rem", fontWeight: 600, color: "var(--slate-600)" }}>
                  {q.label}
                </span>
              </button>
            ))}
          </div>
        </div>
      </div>

      {result && (
        <div className="card" style={{ borderTop: "4px solid var(--navy-900)" }}>
          <div className="card-header">
            <div style={{ display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
              <PlateChip plate={result.final_plate} />
              <StatusBadge status={result.status} />
              <span className="mono" style={{ fontSize: "0.8rem", color: "var(--slate-500)" }}>
                {result.transaction_id}
              </span>
            </div>
            <button
              className="btn btn-outline btn-sm"
              onClick={() =>
                downloadProtectedFile(
                  `/api/reports/pdf/${result.transaction_id}`,
                  `verification_${result.transaction_id}.pdf`
                )
              }
            >
              <Download size={14} /> PDF Certificate
            </button>
          </div>

          <div className="grid-2">
            <div>
              <div style={{ fontSize: "0.82rem", fontWeight: 700, marginBottom: 6 }}>
                Evaluation Reasoning
              </div>
              <ul style={{ paddingLeft: 18, fontSize: "0.84rem", color: "var(--slate-700)", display: "grid", gap: 5 }}>
                {(result.reasons || []).map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            </div>

            <div style={{ display: "grid", gap: 10 }}>
              {result.matched_vehicle && (
                <div style={{ background: "var(--slate-50)", padding: 12, borderRadius: 8, border: "1px solid var(--slate-200)", fontSize: "0.82rem" }}>
                  <div>
                    <strong>{result.matched_vehicle.manufacturer} {result.matched_vehicle.vehicle_model}</strong>{" "}
                    &middot; {result.matched_vehicle.colour} {result.matched_vehicle.vehicle_type} ({result.matched_vehicle.fuel_type})
                  </div>
                  <div style={{ marginTop: 4 }}>
                    Registry Status: <RegStatusBadge status={result.matched_vehicle.registration_status} />
                  </div>
                </div>
              )}
              <div className="card-navy" style={{ padding: 12 }}>
                <div style={{ fontSize: "0.72rem", color: "#93c5fd", fontWeight: 700 }}>
                  <ShieldCheck size={13} style={{ verticalAlign: "middle", marginRight: 5 }} />
                  BLOCKCHAIN BLOCK #{result.block_index}
                </div>
                <div className="mono" style={{ fontSize: "0.72rem", wordBreak: "break-all", marginTop: 4 }}>
                  {result.block_hash}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
