import React, { useEffect, useState } from "react";
import { Cpu, KeyRound, Save, Settings as SettingsIcon } from "lucide-react";
import { api } from "../services/api";

export default function SettingsPage() {
  const [settings, setSettings] = useState({
    ocr_confidence_threshold: "0.65",
    duplicate_window_minutes: "15",
    yolo_confidence_threshold: "0.25",
    active_checkpoint: "NH-48 Electronic City Toll Plaza (Sim-01)",
    enable_ai_fallback: "true",
  });
  const [aiStatus, setAiStatus] = useState(null);
  const [saveMsg, setSaveMsg] = useState("");
  const [pwForm, setPwForm] = useState({ current_password: "", new_password: "" });
  const [pwMsg, setPwMsg] = useState("");
  const [pwErr, setPwErr] = useState("");

  useEffect(() => {
    api.getSettings().then((res) => {
      if (res.settings) setSettings((prev) => ({ ...prev, ...res.settings }));
      if (res.ai_status) setAiStatus(res.ai_status);
    });
  }, []);

  const handleSaveSettings = async (e) => {
    e.preventDefault();
    setSaveMsg("");
    await api.updateSettings({
      ocr_confidence_threshold: settings.ocr_confidence_threshold,
      duplicate_window_minutes: settings.duplicate_window_minutes,
      yolo_confidence_threshold: settings.yolo_confidence_threshold,
      active_checkpoint: settings.active_checkpoint,
      enable_ai_fallback: settings.enable_ai_fallback,
    });
    setSaveMsg("System thresholds and checkpoint settings updated successfully.");
  };

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    setPwMsg("");
    setPwErr("");
    try {
      const res = await api.changePassword(pwForm.current_password, pwForm.new_password);
      setPwMsg(res.message);
      setPwForm({ current_password: "", new_password: "" });
    } catch (err) {
      setPwErr(err.message);
    }
  };

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <SettingsIcon size={18} color="#3b82f6" />
              <div>
                <div className="card-title">Fraud &amp; AI Detection Thresholds</div>
                <div className="card-subtitle">Tune confidence boundaries and duplicate detection windows</div>
              </div>
            </div>
          </div>

          {saveMsg && <div className="alert-success" style={{ marginBottom: 14 }}>{saveMsg}</div>}

          <form onSubmit={handleSaveSettings}>
            <div className="form-group">
              <label className="form-label">
                OCR Confidence Threshold (Routes below this to MANUAL REVIEW)
              </label>
              <input
                type="number"
                step="0.05"
                min="0.1"
                max="0.99"
                className="input"
                value={settings.ocr_confidence_threshold}
                onChange={(e) => setSettings({ ...settings, ocr_confidence_threshold: e.target.value })}
              />
            </div>

            <div className="form-group">
              <label className="form-label">Duplicate Activity Window (Minutes)</label>
              <input
                type="number"
                min="1"
                max="1440"
                className="input"
                value={settings.duplicate_window_minutes}
                onChange={(e) => setSettings({ ...settings, duplicate_window_minutes: e.target.value })}
              />
            </div>

            <div className="form-group">
              <label className="form-label">YOLOv8 Confidence Threshold</label>
              <input
                type="number"
                step="0.05"
                min="0.05"
                max="0.95"
                className="input"
                value={settings.yolo_confidence_threshold}
                onChange={(e) => setSettings({ ...settings, yolo_confidence_threshold: e.target.value })}
              />
            </div>

            <div className="form-group">
              <label className="form-label">Default Active Simulated Checkpoint</label>
              <input
                className="input"
                value={settings.active_checkpoint}
                onChange={(e) => setSettings({ ...settings, active_checkpoint: e.target.value })}
              />
            </div>

            <button type="submit" className="btn btn-primary">
              <Save size={15} /> Save Configuration
            </button>
          </form>
        </div>

        <div style={{ display: "grid", gap: 20, alignContent: "start" }}>
          <div className="card">
            <div className="card-header">
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <Cpu size={18} color="#3b82f6" />
                <div>
                  <div className="card-title">AI &amp; OCR Runtime Diagnostics</div>
                  <div className="card-subtitle">Live status of YOLOv8, OpenCV, and EasyOCR engines</div>
                </div>
              </div>
            </div>

            {aiStatus ? (
              <div style={{ display: "grid", gap: 10, fontSize: "0.84rem" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: 10, background: "var(--slate-50)", borderRadius: 8 }}>
                  <span><strong>Plate/Vehicle Detector:</strong> {aiStatus.yolo_engine}</span>
                  <span className={aiStatus.yolo_available ? "badge badge-verified" : "badge badge-suspicious"}>
                    {aiStatus.yolo_available ? "ACTIVE" : "FALLBACK"}
                  </span>
                </div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: 10, background: "var(--slate-50)", borderRadius: 8 }}>
                  <span><strong>OCR Engine:</strong> {aiStatus.ocr_engine}</span>
                  <span className={aiStatus.ocr_available ? "badge badge-verified" : "badge badge-suspicious"}>
                    {aiStatus.ocr_available ? "ACTIVE" : "FALLBACK"}
                  </span>
                </div>
                <div style={{ fontSize: "0.78rem", color: "var(--slate-600)" }}>
                  Fallback Policy: When custom license plate weights are absent, the backend uses
                  pretrained <span className="mono">yolov8n.pt</span> vehicle detection combined
                  with OpenCV morphological localization, or pure OpenCV contour fallback if offline.
                </div>
              </div>
            ) : (
              <div>Loading AI engine diagnostics...</div>
            )}
          </div>

          <div className="card">
            <div className="card-header">
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <KeyRound size={18} color="#3b82f6" />
                <div>
                  <div className="card-title">Change Administrator Password</div>
                  <div className="card-subtitle">Updates PBKDF2-SHA256 credentials in SQLite</div>
                </div>
              </div>
            </div>

            {pwMsg && <div className="alert-success" style={{ marginBottom: 12 }}>{pwMsg}</div>}
            {pwErr && <div className="alert-danger" style={{ marginBottom: 12 }}>{pwErr}</div>}

            <form onSubmit={handlePasswordChange}>
              <div className="form-group">
                <label className="form-label">Current Password</label>
                <input
                  type="password"
                  className="input"
                  value={pwForm.current_password}
                  onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })}
                  required
                />
              </div>
              <div className="form-group">
                <label className="form-label">New Password (min 6 chars)</label>
                <input
                  type="password"
                  className="input"
                  minLength={6}
                  value={pwForm.new_password}
                  onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })}
                  required
                />
              </div>
              <button type="submit" className="btn btn-outline">Update Password</button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}
