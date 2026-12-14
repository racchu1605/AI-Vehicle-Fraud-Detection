import React, { useEffect, useRef, useState } from "react";
import {
  Camera,
  CheckCircle,
  Cpu,
  Download,
  Edit3,
  Image as ImageIcon,
  Sparkles,
  Upload,
} from "lucide-react";
import { api, downloadProtectedFile } from "../services/api";
import { PlateChip, RegStatusBadge, StatusBadge } from "../components/StatusBadge";

const CHECKPOINTS = [
  "NH-48 Electronic City Toll Plaza (Sim-01)",
  "Mumbai-Pune Expressway Khalapur Gate (Sim-02)",
  "Delhi DND Flyway Sector-15 Checkpoint (Sim-03)",
  "Hyderabad ORR Gachibowli Junction (Sim-04)",
];

export default function VehicleDetectionPage() {
  const fileInputRef = useRef(null);
  const [samples, setSamples] = useState([]);
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [checkpoint, setCheckpoint] = useState(CHECKPOINTS[0]);
  const [obsType, setObsType] = useState("");
  const [obsColour, setObsColour] = useState("");
  const [obsMake, setObsMake] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [correctedPlate, setCorrectedPlate] = useState("");
  const [correcting, setCorrecting] = useState(false);

  useEffect(() => {
    api.getSamples().then((res) => setSamples(res.samples || [])).catch(() => {});
  }, []);

  const handleFilePick = (file) => {
    if (!file) return;
    const ext = file.name.split(".").pop()?.toLowerCase();
    if (!["jpg", "jpeg", "png"].includes(ext)) {
      setError("Only JPG, JPEG, and PNG images are supported.");
      return;
    }
    setError("");
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  };

  const buildFormData = (includeFile = true) => {
    const fd = new FormData();
    if (includeFile && selectedFile) fd.append("file", selectedFile);
    if (checkpoint) fd.append("checkpoint_name", checkpoint);
    if (obsType) fd.append("observed_vehicle_type", obsType);
    if (obsColour) fd.append("observed_colour", obsColour);
    if (obsMake) fd.append("observed_manufacturer", obsMake);
    return fd;
  };

  const runUploadDetection = async () => {
    if (!selectedFile) {
      setError("Please select a JPG, JPEG, or PNG vehicle image first.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const data = await api.analyzeUpload(buildFormData(true));
      setResult(data);
      setCorrectedPlate(data.final_plate === "UNREADABLE" ? "" : data.final_plate);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const runSampleDetection = async (sample) => {
    setLoading(true);
    setError("");
    setPreviewUrl(sample.image_url);
    setSelectedFile(null);
    try {
      const data = await api.analyzeSample(sample.filename, buildFormData(false));
      setResult(data);
      setCorrectedPlate(data.final_plate === "UNREADABLE" ? "" : data.final_plate);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCorrection = async (e) => {
    e.preventDefault();
    if (!result || !correctedPlate.trim()) return;
    setCorrecting(true);
    setError("");
    try {
      const updated = await api.correctOcr(result.transaction_id, {
        corrected_plate: correctedPlate,
        checkpoint_name: checkpoint,
        observed_vehicle_type: obsType || undefined,
        observed_colour: obsColour || undefined,
        observed_manufacturer: obsMake || undefined,
      });
      setResult(updated);
      setCorrectedPlate(updated.final_plate);
    } catch (err) {
      setError(err.message);
    } finally {
      setCorrecting(false);
    }
  };

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div className="grid-2">
        {/* Upload & Configuration Card */}
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">1. Upload Vehicle Image (JPG / JPEG / PNG)</div>
              <div className="card-subtitle">
                Detects plate with YOLOv8 + OpenCV, crops region, and runs EasyOCR
              </div>
            </div>
          </div>

          <div
            className="dropzone"
            onClick={() => fileInputRef.current?.click()}
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              handleFilePick(e.dataTransfer.files?.[0]);
            }}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".jpg,.jpeg,.png,image/jpeg,image/png"
              style={{ display: "none" }}
              onChange={(e) => handleFilePick(e.target.files?.[0])}
            />
            <Upload size={28} color="#3b82f6" style={{ marginBottom: 8 }} />
            <div style={{ fontWeight: 700, color: "var(--navy-900)" }}>
              {selectedFile ? selectedFile.name : "Click or drag & drop vehicle image here"}
            </div>
            <div style={{ fontSize: "0.78rem", color: "var(--slate-500)", marginTop: 4 }}>
              Supported formats: JPG, JPEG, PNG &middot; 100% software pipeline
            </div>
          </div>

          {previewUrl && (
            <div style={{ marginTop: 12, textAlign: "center" }}>
              <img
                src={previewUrl}
                alt="Selected preview"
                style={{ maxHeight: 165, borderRadius: 8, border: "1px solid var(--slate-200)" }}
              />
            </div>
          )}

          <div style={{ marginTop: 16, display: "grid", gap: 10 }}>
            <div className="form-group" style={{ marginBottom: 0 }}>
              <label className="form-label">Simulated Traffic Checkpoint</label>
              <select className="select" value={checkpoint} onChange={(e) => setCheckpoint(e.target.value)}>
                {CHECKPOINTS.map((cp) => (
                  <option key={cp} value={cp}>{cp}</option>
                ))}
              </select>
            </div>

            <div className="grid-3">
              <div className="form-group" style={{ marginBottom: 0 }}>
                <label className="form-label">Observed Type (Optional)</label>
                <select className="select" value={obsType} onChange={(e) => setObsType(e.target.value)}>
                  <option value="">Auto (AI Estimate)</option>
                  <option value="Car">Car</option>
                  <option value="SUV">SUV</option>
                  <option value="Motorcycle">Motorcycle</option>
                  <option value="Truck">Truck</option>
                  <option value="Van">Van</option>
                </select>
              </div>
              <div className="form-group" style={{ marginBottom: 0 }}>
                <label className="form-label">Observed Colour (Optional)</label>
                <input
                  className="input"
                  placeholder="e.g. Red"
                  value={obsColour}
                  onChange={(e) => setObsColour(e.target.value)}
                />
              </div>
              <div className="form-group" style={{ marginBottom: 0 }}>
                <label className="form-label">Observed Make (Optional)</label>
                <input
                  className="input"
                  placeholder="e.g. Honda"
                  value={obsMake}
                  onChange={(e) => setObsMake(e.target.value)}
                />
              </div>
            </div>
          </div>

          {error && <div className="alert-danger" style={{ marginTop: 12 }}>{error}</div>}

          <button
            className="btn btn-primary"
            style={{ width: "100%", marginTop: 14, padding: "11px 16px" }}
            disabled={loading || !selectedFile}
            onClick={runUploadDetection}
          >
            <Camera size={16} />
            {loading ? "Running YOLOv8 + EasyOCR + Blockchain..." : "Detect Number Plate & Verify"}
          </button>
        </div>

        {/* Built-in Demo Sample Gallery */}
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Or Test With Built-In Indian Vehicle Samples</div>
              <div className="card-subtitle">
                1-click live demo images covering Verified, Suspicious, Fraud Alert, Unknown &amp; Manual Review
              </div>
            </div>
            <Sparkles size={18} color="#3b82f6" />
          </div>

          <div style={{ display: "grid", gap: 10, maxHeight: 430, overflowY: "auto" }}>
            {samples.map((s) => (
              <div
                key={s.filename}
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: 12,
                  padding: 10,
                  border: "1px solid var(--slate-200)",
                  borderRadius: 10,
                  background: "var(--slate-50)",
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                  <img
                    src={s.image_url}
                    alt={s.title}
                    style={{ width: 72, height: 46, objectFit: "cover", borderRadius: 6, border: "1px solid var(--slate-300)" }}
                  />
                  <div>
                    <div style={{ fontSize: "0.84rem", fontWeight: 700, color: "var(--navy-900)" }}>
                      {s.title}
                    </div>
                    <div style={{ marginTop: 3 }}>
                      <StatusBadge status={s.expected} />
                    </div>
                  </div>
                </div>
                <button
                  className="btn btn-accent btn-sm"
                  disabled={loading}
                  onClick={() => runSampleDetection(s)}
                >
                  Run AI
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Detection Output Results */}
      {result && (
        <div className="card" style={{ borderTop: "4px solid var(--navy-900)" }}>
          <div className="card-header" style={{ flexWrap: "wrap" }}>
            <div>
              <div style={{ fontSize: "0.75rem", fontWeight: 700, color: "var(--slate-500)" }}>
                DETECTION &amp; VERIFICATION RESULT &middot;{" "}
                <span className="mono">{result.transaction_id}</span>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 12, marginTop: 6, flexWrap: "wrap" }}>
                <PlateChip plate={result.final_plate} />
                <StatusBadge status={result.status} />
                <span className="badge badge-unknown">
                  <Cpu size={12} /> {result.ai_engine}
                </span>
                <span className="badge badge-unknown">OCR: {result.ocr_engine}</span>
              </div>
            </div>

            <button
              className="btn btn-primary btn-sm"
              onClick={() =>
                downloadProtectedFile(
                  `/api/reports/pdf/${result.transaction_id}`,
                  `verification_${result.transaction_id}.pdf`
                )
              }
            >
              <Download size={14} /> Download PDF Report
            </button>
          </div>

          {/* Annotated & Cropped Images */}
          <div className="grid-2" style={{ marginBottom: 18 }}>
            <div style={{ background: "var(--slate-100)", padding: 12, borderRadius: 10 }}>
              <div style={{ fontSize: "0.78rem", fontWeight: 700, marginBottom: 8, display: "flex", alignItems: "center", gap: 6 }}>
                <ImageIcon size={14} /> Bounding Box Detection Output
              </div>
              {result.annotated_image_path && (
                <img
                  src={result.annotated_image_path}
                  alt="Bounding box annotated"
                  style={{ width: "100%", maxHeight: 270, objectFit: "contain", borderRadius: 8 }}
                />
              )}
            </div>

            <div style={{ display: "grid", gap: 12, alignContent: "start" }}>
              <div style={{ background: "var(--slate-100)", padding: 12, borderRadius: 10 }}>
                <div style={{ fontSize: "0.78rem", fontWeight: 700, marginBottom: 8 }}>
                  Cropped Number Plate &amp; OCR Confidence
                </div>
                {result.cropped_plate_path && (
                  <img
                    src={result.cropped_plate_path}
                    alt="Cropped number plate"
                    style={{
                      width: "100%",
                      maxHeight: 110,
                      objectFit: "contain",
                      background: "#fff",
                      borderRadius: 6,
                      border: "1px solid var(--slate-300)",
                    }}
                  />
                )}
                <div style={{ marginTop: 10 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.8rem", fontWeight: 600 }}>
                    <span>EasyOCR Confidence</span>
                    <span>{(result.ocr_confidence * 100).toFixed(1)}%</span>
                  </div>
                  <div style={{ height: 8, background: "var(--slate-200)", borderRadius: 999, marginTop: 4, overflow: "hidden" }}>
                    <div
                      style={{
                        width: `${Math.min(100, Math.round(result.ocr_confidence * 100))}%`,
                        height: "100%",
                        background: result.ocr_confidence >= 0.65 ? "#059669" : "#d97706",
                      }}
                    />
                  </div>
                </div>
              </div>

              {/* Manual OCR Correction Box */}
              <form
                onSubmit={handleCorrection}
                style={{
                  padding: 12,
                  borderRadius: 10,
                  border: "1px solid #c7d2fe",
                  background: "#eef2ff",
                }}
              >
                <div style={{ fontSize: "0.8rem", fontWeight: 700, color: "#312e81", display: "flex", alignItems: "center", gap: 6 }}>
                  <Edit3 size={14} /> Manual OCR Correction &amp; Re-Verification
                </div>
                <div style={{ fontSize: "0.75rem", color: "#4338ca", margin: "4px 0 8px" }}>
                  Correct uncertain or misread OCR characters and commit an updated audit block:
                </div>
                <div style={{ display: "flex", gap: 8 }}>
                  <input
                    className="input mono"
                    value={correctedPlate}
                    onChange={(e) => setCorrectedPlate(e.target.value.toUpperCase())}
                    placeholder="e.g. DL04CA9012"
                    required
                  />
                  <button type="submit" className="btn btn-primary btn-sm" disabled={correcting}>
                    <CheckCircle size={14} />
                    {correcting ? "Updating..." : "Re-Verify"}
                  </button>
                </div>
              </form>
            </div>
          </div>

          {/* Reasoning + DB + Blockchain Proof */}
          <div className="grid-2">
            <div style={{ background: "var(--slate-50)", padding: 14, borderRadius: 10, border: "1px solid var(--slate-200)" }}>
              <div style={{ fontSize: "0.84rem", fontWeight: 700, color: "var(--navy-900)", marginBottom: 8 }}>
                Fraud Classification Reasons
              </div>
              <ul style={{ paddingLeft: 18, fontSize: "0.84rem", color: "var(--slate-700)", display: "grid", gap: 5 }}>
                {(result.reasons || []).map((reason, idx) => (
                  <li key={idx}>{reason}</li>
                ))}
              </ul>
              <div style={{ marginTop: 10, fontSize: "0.74rem", color: "var(--slate-500)" }}>
                {result.disclaimer}
              </div>
            </div>

            <div style={{ display: "grid", gap: 12 }}>
              <div style={{ background: "var(--slate-50)", padding: 14, borderRadius: 10, border: "1px solid var(--slate-200)" }}>
                <div style={{ fontSize: "0.84rem", fontWeight: 700, color: "var(--navy-900)", marginBottom: 6 }}>
                  Matched Local Vehicle Record
                </div>
                {result.matched_vehicle ? (
                  <div style={{ fontSize: "0.82rem", display: "grid", gap: 4 }}>
                    <div>
                      <strong>{result.matched_vehicle.manufacturer} {result.matched_vehicle.vehicle_model}</strong>{" "}
                      ({result.matched_vehicle.registration_year})
                    </div>
                    <div>
                      Type: {result.matched_vehicle.vehicle_type} &middot; Colour: {result.matched_vehicle.colour} &middot; Fuel: {result.matched_vehicle.fuel_type}
                    </div>
                    <div>
                      Status: <RegStatusBadge status={result.matched_vehicle.registration_status} />
                    </div>
                    <div style={{ color: "var(--slate-500)", fontSize: "0.76rem" }}>
                      {result.matched_vehicle.rto_location}
                    </div>
                  </div>
                ) : (
                  <div style={{ fontSize: "0.82rem", color: "var(--slate-500)" }}>
                    No record found in local fictional SQLite database.
                  </div>
                )}
              </div>

              <div className="card-navy" style={{ padding: 14 }}>
                <div style={{ fontSize: "0.72rem", color: "#93c5fd", fontWeight: 700 }}>
                  IMMUTABLE BLOCKCHAIN RECEIPT &middot; BLOCK #{result.block_index}
                </div>
                <div className="mono" style={{ fontSize: "0.74rem", wordBreak: "break-all", marginTop: 4 }}>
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
