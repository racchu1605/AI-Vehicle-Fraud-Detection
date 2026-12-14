import React, { useEffect, useState } from "react";
import { AlertTriangle, Blocks, CheckCircle2, Link as LinkIcon, RefreshCw, ShieldAlert } from "lucide-react";
import { api } from "../services/api";
import { PlateChip, StatusBadge } from "../components/StatusBadge";

export default function BlockchainExplorerPage() {
  const [blocks, setBlocks] = useState([]);
  const [integrity, setIntegrity] = useState(null);
  const [loading, setLoading] = useState(true);
  const [expandedIndex, setExpandedIndex] = useState(null);
  const [tamperBlockIdx, setTamperBlockIdx] = useState(1);
  const [tamperFakeStatus, setTamperFakeStatus] = useState("TAMPERED_VERIFIED");
  const [tamperMsg, setTamperMsg] = useState("");

  const loadChain = async () => {
    setLoading(true);
    try {
      const res = await api.getBlockchainBlocks(200);
      setBlocks(res.blocks || []);
      setIntegrity(res.integrity);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadChain();
  }, []);

  const handleVerify = async () => {
    const res = await api.verifyBlockchain();
    setIntegrity(res);
  };

  const handleSimulateTamper = async (e) => {
    e.preventDefault();
    setTamperMsg("");
    try {
      const res = await api.simulateTamper({
        block_index: Number(tamperBlockIdx),
        fake_status: tamperFakeStatus,
      });
      setIntegrity(res);
      await loadChain();
      setTamperMsg(`Tamper injected on Block #${tamperBlockIdx}. SHA-256 verification immediately detected corruption!`);
    } catch (err) {
      setTamperMsg(err.message);
    }
  };

  const handleRestoreTamper = async () => {
    setTamperMsg("");
    const res = await api.restoreTamper();
    setIntegrity(res);
    await loadChain();
    setTamperMsg("Demo tampered block restored to its valid original state.");
  };

  return (
    <div style={{ display: "grid", gap: 20 }}>
      {/* Integrity Status Banner */}
      <div
        className={integrity?.is_valid ? "card-navy" : "alert-danger"}
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: 14,
          padding: 20,
          borderRadius: 14,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          {integrity?.is_valid ? (
            <CheckCircle2 size={34} color="#34d399" />
          ) : (
            <ShieldAlert size={34} color="#dc2626" />
          )}
          <div>
            <div style={{ fontSize: "0.75rem", fontWeight: 700, opacity: 0.85, textTransform: "uppercase" }}>
              SHA-256 Hash-Linked Persistent Ledger
            </div>
            <div style={{ fontSize: "1.2rem", fontWeight: 800, marginTop: 2 }}>
              {integrity?.is_valid
                ? `Blockchain Integrity Verified (${integrity?.total_blocks || 0} Blocks Valid)`
                : `TAMPERING DETECTED (${integrity?.tampered_count || 0} Corrupted Block(s))`}
            </div>
          </div>
        </div>

        <button className="btn btn-accent" onClick={handleVerify}>
          <RefreshCw size={15} /> Verify Chain Integrity
        </button>
      </div>

      {/* Tampered Block Details if any */}
      {integrity && !integrity.is_valid && (
        <div className="alert-danger">
          <div style={{ fontWeight: 700, marginBottom: 6 }}>Tamper Audit Diagnostics:</div>
          {integrity.tampered_blocks.map((tb) => (
            <div key={tb.block_index} style={{ marginBottom: 8, fontSize: "0.82rem" }}>
              <strong>Block #{tb.block_index} ({tb.registration_number}):</strong>{" "}
              {tb.issues.join(" | ")}
            </div>
          ))}
        </div>
      )}

      {/* Live Tamper Detection Demo Box (for BTech Viva) */}
      <div className="card">
        <div className="card-header">
          <div>
            <div className="card-title">Tamper Detection Live Demonstration</div>
            <div className="card-subtitle">
              Demonstrate SHA-256 immutability by altering a SQLite block field without recomputing hashes
            </div>
          </div>
          <AlertTriangle size={18} color="#d97706" />
        </div>

        <form
          onSubmit={handleSimulateTamper}
          style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "flex-end" }}
        >
          <div className="form-group" style={{ marginBottom: 0, width: 150 }}>
            <label className="form-label">Target Block #</label>
            <input
              type="number"
              min={1}
              className="input"
              value={tamperBlockIdx}
              onChange={(e) => setTamperBlockIdx(e.target.value)}
            />
          </div>
          <div className="form-group" style={{ marginBottom: 0, width: 240 }}>
            <label className="form-label">Injected Fake Status</label>
            <input
              className="input"
              value={tamperFakeStatus}
              onChange={(e) => setTamperFakeStatus(e.target.value)}
            />
          </div>
          <button type="submit" className="btn btn-danger" disabled={blocks.length <= 1}>
            Simulate DB Tamper
          </button>
          {integrity?.demo_tamper_active && (
            <button type="button" className="btn btn-outline" onClick={handleRestoreTamper}>
              Restore Valid Demo Chain
            </button>
          )}
        </form>
        {tamperMsg && (
          <div style={{ marginTop: 10, fontSize: "0.82rem", fontWeight: 600, color: "var(--navy-900)" }}>
            {tamperMsg}
          </div>
        )}
      </div>

      {/* Block List */}
      <div style={{ display: "grid", gap: 14 }}>
        {loading ? (
          <div className="card">Loading blockchain blocks...</div>
        ) : (
          blocks.map((b) => {
            const isTampered = integrity?.tampered_blocks?.some((tb) => tb.block_index === b.block_index);
            const isExpanded = expandedIndex === b.block_index;
            return (
              <div
                key={b.block_index}
                className="card"
                style={{
                  borderLeft: `5px solid ${
                    isTampered ? "#dc2626" : b.block_index === 0 ? "#3b82f6" : "#059669"
                  }`,
                }}
              >
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    flexWrap: "wrap",
                    gap: 10,
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                    <span className="badge" style={{ background: "var(--navy-900)", color: "#fff" }}>
                      <Blocks size={13} /> BLOCK #{b.block_index}
                    </span>
                    <span className="mono" style={{ fontSize: "0.78rem", color: "var(--slate-600)" }}>
                      {b.transaction_id}
                    </span>
                    {b.block_index === 0 ? (
                      <span className="badge badge-manual">GENESIS BLOCK</span>
                    ) : (
                      <>
                        <PlateChip plate={b.registration_number} />
                        <StatusBadge status={b.verification_status} />
                      </>
                    )}
                    {isTampered && <span className="badge badge-fraud">HASH MISMATCH</span>}
                  </div>

                  <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                    <span className="mono" style={{ fontSize: "0.74rem", color: "var(--slate-500)" }}>
                      {b.timestamp}
                    </span>
                    <button
                      className="btn btn-outline btn-sm"
                      onClick={() => setExpandedIndex(isExpanded ? null : b.block_index)}
                    >
                      {isExpanded ? "Hide Payload" : "Inspect Payload"}
                    </button>
                  </div>
                </div>

                <div
                  style={{
                    marginTop: 12,
                    display: "grid",
                    gap: 6,
                    background: "var(--slate-50)",
                    padding: 10,
                    borderRadius: 8,
                    fontSize: "0.75rem",
                  }}
                >
                  <div className="mono" style={{ wordBreak: "break-all" }}>
                    <LinkIcon size={12} style={{ verticalAlign: "middle", marginRight: 5 }} />
                    <strong>Prev Hash:</strong> {b.previous_hash}
                  </div>
                  <div className="mono" style={{ wordBreak: "break-all", color: isTampered ? "#dc2626" : "#065f46" }}>
                    <strong>Curr Hash:</strong> {b.current_hash}
                  </div>
                </div>

                {isExpanded && (
                  <pre
                    className="mono"
                    style={{
                      marginTop: 10,
                      padding: 12,
                      background: "var(--navy-950)",
                      color: "#e2e8f0",
                      borderRadius: 8,
                      fontSize: "0.76rem",
                      overflowX: "auto",
                    }}
                  >
                    {JSON.stringify(b.payload, null, 2)}
                  </pre>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
