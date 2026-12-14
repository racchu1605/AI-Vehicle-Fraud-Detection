import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Blocks, Cpu, Database, Lock, ShieldCheck, User } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("Admin@2026");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(username, password);
      navigate("/", { replace: true });
    } catch (err) {
      setError(err.message || "Login failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-page">
      <div className="login-shell">
        <div className="login-hero">
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 24 }}>
              <div className="brand-icon">
                <ShieldCheck size={22} strokeWidth={2.4} />
              </div>
              <div>
                <div style={{ fontWeight: 800, fontSize: "1.05rem" }}>ANPR Guard</div>
                <div style={{ fontSize: "0.72rem", color: "#93c5fd", letterSpacing: "0.06em" }}>
                  BTECH MAJOR PROJECT
                </div>
              </div>
            </div>

            <h1 style={{ fontSize: "1.55rem", fontWeight: 800, lineHeight: 1.25, marginBottom: 14 }}>
              AI-Powered Fraudulent Vehicle Number Plate Detection &amp; Smart Traffic Management
            </h1>
            <p style={{ fontSize: "0.88rem", color: "#cbd5e1", lineHeight: 1.6 }}>
              100% software-based intelligent traffic enforcement platform integrating Deep Learning,
              Optical Character Recognition, local SQLite sample Indian vehicle records, and a
              SHA-256 hash-linked blockchain ledger.
            </p>
          </div>

          <div style={{ display: "grid", gap: 10, marginTop: 28 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 10, fontSize: "0.82rem", color: "#e2e8f0" }}>
              <Cpu size={16} color="#22d3ee" />
              <span>YOLOv8 + OpenCV + EasyOCR Pipeline (with Documented Fallback)</span>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 10, fontSize: "0.82rem", color: "#e2e8f0" }}>
              <Database size={16} color="#22d3ee" />
              <span>Local Fictional Indian Vehicle Registry (No Live VAHAN/RTO)</span>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 10, fontSize: "0.82rem", color: "#e2e8f0" }}>
              <Blocks size={16} color="#22d3ee" />
              <span>Persistent SHA-256 Hash-Linked Audit Blockchain</span>
            </div>
          </div>
        </div>

        <div className="login-form-pane">
          <div style={{ marginBottom: 22 }}>
            <div style={{ fontSize: "0.74rem", fontWeight: 700, color: "var(--blue-500)", textTransform: "uppercase" }}>
              Administrator Portal
            </div>
            <h2 style={{ fontSize: "1.45rem", fontWeight: 800, color: "var(--navy-900)", marginTop: 4 }}>
              Sign in to Command Center
            </h2>
            <p style={{ fontSize: "0.84rem", color: "var(--slate-500)", marginTop: 4 }}>
              Enter authorized administrator credentials to access protected traffic dashboards.
            </p>
          </div>

          {error && (
            <div className="alert-danger" style={{ marginBottom: 14 }}>
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit}>
            <div className="form-group">
              <label className="form-label" htmlFor="username">
                Username
              </label>
              <div style={{ position: "relative" }}>
                <User
                  size={16}
                  style={{ position: "absolute", left: 11, top: 11, color: "var(--slate-400)" }}
                />
                <input
                  id="username"
                  className="input"
                  style={{ paddingLeft: 34 }}
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="admin"
                  required
                />
              </div>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="password">
                Password
              </label>
              <div style={{ position: "relative" }}>
                <Lock
                  size={16}
                  style={{ position: "absolute", left: 11, top: 11, color: "var(--slate-400)" }}
                />
                <input
                  id="password"
                  type="password"
                  className="input"
                  style={{ paddingLeft: 34 }}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter password"
                  required
                />
              </div>
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={loading}
              style={{ width: "100%", padding: "11px 16px", marginTop: 6 }}
            >
              {loading ? "Authenticating..." : "Sign In to Dashboard"}
            </button>
          </form>

          <div
            style={{
              marginTop: 20,
              padding: "10px 12px",
              background: "var(--slate-100)",
              borderRadius: 8,
              fontSize: "0.78rem",
              color: "var(--slate-600)",
            }}
          >
            <strong>Default Demo Credentials:</strong>{" "}
            <span className="mono">admin</span> / <span className="mono">Admin@2026</span>
          </div>
        </div>
      </div>
    </div>
  );
}
