import React from "react";
import { AlertOctagon, AlertTriangle, CheckCircle2, Eye, HelpCircle } from "lucide-react";

const STATUS_STYLES = {
  VERIFIED: { cls: "badge badge-verified", Icon: CheckCircle2 },
  SUSPICIOUS: { cls: "badge badge-suspicious", Icon: AlertTriangle },
  "FRAUD ALERT": { cls: "badge badge-fraud", Icon: AlertOctagon },
  UNKNOWN: { cls: "badge badge-unknown", Icon: HelpCircle },
  "MANUAL REVIEW": { cls: "badge badge-manual", Icon: Eye },
};

export function StatusBadge({ status }) {
  const cfg = STATUS_STYLES[status] || { cls: "badge badge-unknown", Icon: HelpCircle };
  const Icon = cfg.Icon;
  return (
    <span className={cfg.cls}>
      <Icon size={13} />
      {status}
    </span>
  );
}

export function PlateChip({ plate }) {
  return (
    <span className="plate-chip">
      <span className="plate-chip-ind">IND</span>
      <span className="plate-chip-text">{plate || "UNREADABLE"}</span>
    </span>
  );
}

export function RegStatusBadge({ status }) {
  const map = {
    ACTIVE: "badge badge-verified",
    EXPIRED: "badge badge-suspicious",
    SUSPENDED: "badge badge-fraud",
    BLACKLISTED: "badge badge-fraud",
  };
  return <span className={map[status] || "badge badge-unknown"}>{status}</span>;
}
