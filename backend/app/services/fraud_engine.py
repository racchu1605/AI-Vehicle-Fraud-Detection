import json
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from app.db.database import get_connection

VALID_INDIAN_STATE_CODES = {
    "AN", "AP", "AR", "AS", "BR", "CG", "CH", "DD", "DL", "DN",
    "GA", "GJ", "HP", "HR", "JH", "JK", "KA", "KL", "LA", "LD",
    "MH", "ML", "MN", "MP", "MZ", "NL", "OD", "OR", "PB", "PY",
    "RJ", "SK", "TN", "TR", "TS", "UK", "UP", "WB",
}

STANDARD_INDIAN_REGEX = re.compile(r"^([A-Z]{2})([0-9]{2})([A-Z]{1,3})([0-9]{4})$")
BHARAT_SERIES_REGEX = re.compile(r"^([0-9]{2})BH([0-9]{4})([A-Z]{1,2})$")

FOUR_WHEELER_GROUP = {"car", "suv", "van", "ev", "sedan", "hatchback"}


def normalize_registration(plate: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", plate or "").upper()


def validate_indian_plate_format(plate: str) -> Dict[str, Any]:
    norm = normalize_registration(plate)
    if not norm or norm == "UNREADABLE":
        return {
            "is_valid": False,
            "series_type": "UNREADABLE",
            "state_code": None,
            "reason": "No readable alphanumeric registration number was extracted.",
        }

    bh_match = BHARAT_SERIES_REGEX.match(norm)
    if bh_match:
        return {
            "is_valid": True,
            "series_type": "BHARAT_SERIES",
            "state_code": "BH",
            "reason": f"Matches Bharat (BH) Series format ({norm}).",
        }

    std_match = STANDARD_INDIAN_REGEX.match(norm)
    if std_match:
        state_code = std_match.group(1)
        if state_code in VALID_INDIAN_STATE_CODES:
            return {
                "is_valid": True,
                "series_type": "STATE_RTO",
                "state_code": state_code,
                "reason": f"Matches standard Indian RTO format for state/UT code '{state_code}'.",
            }
        return {
            "is_valid": False,
            "series_type": "INVALID_STATE_CODE",
            "state_code": state_code,
            "reason": f"State/UT prefix '{state_code}' is not a valid Indian RTO code.",
        }

    return {
        "is_valid": False,
        "series_type": "NON_STANDARD",
        "state_code": None,
        "reason": f"'{norm}' does not match Indian Motor Vehicles Act plate syntax (e.g. KA01AB1234 or 23BH4512AA).",
    }


def get_system_settings() -> Dict[str, str]:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT key, value FROM settings;").fetchall()
        return {r["key"]: r["value"] for r in rows}
    finally:
        conn.close()


def evaluate_vehicle_fraud(
    plate_text: str,
    ocr_confidence: float,
    checkpoint_name: str,
    observed_vehicle_type: Optional[str] = None,
    observed_colour: Optional[str] = None,
    observed_manufacturer: Optional[str] = None,
    is_manual_or_corrected: bool = False,
    observed_from_ai: bool = False,
) -> Dict[str, Any]:
    settings = get_system_settings()
    ocr_threshold = float(settings.get("ocr_confidence_threshold", "0.65"))
    dup_window_minutes = int(float(settings.get("duplicate_window_minutes", "15")))

    norm_plate = normalize_registration(plate_text)
    format_check = validate_indian_plate_format(norm_plate)

    flags: Dict[str, bool] = {
        "invalid_format": not format_check["is_valid"],
        "unknown_plate": False,
        "duplicate_activity": False,
        "inactive_registration": False,
        "detail_mismatch": False,
        "low_ocr_confidence": False,
    }
    reasons: List[str] = []

    # 1. Low OCR confidence check (never classify as fraudulent based solely on uncertain OCR)
    if not is_manual_or_corrected and (ocr_confidence < ocr_threshold or norm_plate in {"", "UNREADABLE"}):
        flags["low_ocr_confidence"] = True
        reasons.append(
            f"OCR confidence ({ocr_confidence:.1%}) is below configured threshold ({ocr_threshold:.0%}). "
            "Routed to MANUAL REVIEW — uncertain OCR is never classified as fraud automatically."
        )

    conn = get_connection()
    try:
        vehicle_row = conn.execute(
            "SELECT * FROM vehicles WHERE registration_number = ?;",
            (norm_plate,),
        ).fetchone()
        matched_vehicle = dict(vehicle_row) if vehicle_row else None

        # Duplicate activity check in recent verifications
        cutoff_iso = (datetime.now(timezone.utc) - timedelta(minutes=dup_window_minutes)).isoformat()
        recent_rows = conn.execute(
            """
            SELECT transaction_id, checkpoint_name, created_at, status
            FROM verifications
            WHERE final_plate = ? AND created_at >= ?
            ORDER BY created_at DESC;
            """,
            (norm_plate, cutoff_iso),
        ).fetchall()
    finally:
        conn.close()

    # 2. Format evaluation
    if flags["invalid_format"]:
        reasons.append(format_check["reason"])

    # 3. Database lookup & registration status check
    cross_checkpoint_dup = False
    same_checkpoint_dup = False
    if matched_vehicle is None:
        if not flags["invalid_format"]:
            flags["unknown_plate"] = True
            reasons.append(
                f"Registration '{norm_plate}' is a valid Indian format but was not found in the local fictional vehicle dataset."
            )
    else:
        reg_status = matched_vehicle["registration_status"]
        if reg_status != "ACTIVE":
            flags["inactive_registration"] = True
            reasons.append(
                f"Local vehicle record status is '{reg_status}' (RTO: {matched_vehicle['rto_location']})."
            )

        # 4. Vehicle detail mismatch checks
        mismatches: List[str] = []
        if observed_vehicle_type and observed_vehicle_type.strip():
            obs_vt = observed_vehicle_type.strip().lower()
            db_vt = matched_vehicle["vehicle_type"].strip().lower()
            if observed_from_ai:
                if obs_vt == "car" and db_vt in FOUR_WHEELER_GROUP:
                    pass
                elif obs_vt != db_vt:
                    mismatches.append(f"Vehicle Type (observed '{observed_vehicle_type}' vs registered '{matched_vehicle['vehicle_type']}')")
            else:
                if obs_vt != db_vt:
                    mismatches.append(f"Vehicle Type (observed '{observed_vehicle_type}' vs registered '{matched_vehicle['vehicle_type']}')")

        if observed_colour and observed_colour.strip() and observed_colour.strip().lower() != "unknown":
            obs_c = observed_colour.strip().lower()
            db_c = matched_vehicle["colour"].strip().lower()
            # Allow Silver/Grey similarity only when estimated by automated CV
            if observed_from_ai and {obs_c, db_c} <= {"silver", "grey", "white"}:
                pass
            elif obs_c != db_c:
                mismatches.append(f"Colour (observed '{observed_colour}' vs registered '{matched_vehicle['colour']}')")

        if observed_manufacturer and observed_manufacturer.strip():
            obs_m = observed_manufacturer.strip().lower()
            db_m = matched_vehicle["manufacturer"].strip().lower()
            if obs_m != db_m:
                mismatches.append(f"Manufacturer (observed '{observed_manufacturer}' vs registered '{matched_vehicle['manufacturer']}')")

        if mismatches:
            flags["detail_mismatch"] = True
            reasons.append("Vehicle attribute mismatch detected: " + "; ".join(mismatches) + ".")

    # 5. Duplicate registration activity check
    if norm_plate and norm_plate != "UNREADABLE" and recent_rows:
        flags["duplicate_activity"] = True
        other_checkpoints = [r["checkpoint_name"] for r in recent_rows if r["checkpoint_name"] != checkpoint_name]
        if other_checkpoints:
            cross_checkpoint_dup = True
            reasons.append(
                f"Duplicate plate activity across checkpoints within {dup_window_minutes} min: "
                f"previously seen at '{other_checkpoints[0]}', now detected at '{checkpoint_name}' (possible cloned plate)."
            )
        else:
            same_checkpoint_dup = True
            reasons.append(
                f"Repeated scan of '{norm_plate}' at '{checkpoint_name}' ({len(recent_rows)} prior check(s) in last {dup_window_minutes} min)."
            )

    # 6. Final 5-state classification
    if flags["low_ocr_confidence"]:
        final_status = "MANUAL REVIEW"
    elif matched_vehicle and matched_vehicle["registration_status"] in {"BLACKLISTED", "SUSPENDED"}:
        final_status = "FRAUD ALERT"
    elif flags["detail_mismatch"]:
        final_status = "FRAUD ALERT"
    elif cross_checkpoint_dup:
        final_status = "FRAUD ALERT"
    elif flags["invalid_format"]:
        final_status = "FRAUD ALERT"
    elif matched_vehicle and matched_vehicle["registration_status"] == "EXPIRED":
        final_status = "SUSPICIOUS"
    elif same_checkpoint_dup:
        final_status = "SUSPICIOUS"
    elif flags["unknown_plate"]:
        final_status = "UNKNOWN"
    else:
        final_status = "VERIFIED"
        reasons.append(
            f"Valid Indian registration '{norm_plate}' matched ACTIVE record "
            f"({matched_vehicle['manufacturer']} {matched_vehicle['vehicle_model']}, {matched_vehicle['colour']}) with no anomalies."
        )

    return {
        "normalized_plate": norm_plate or "UNREADABLE",
        "status": final_status,
        "reasons": reasons,
        "fraud_flags": flags,
        "format_check": format_check,
        "matched_vehicle": matched_vehicle,
        "ocr_threshold": ocr_threshold,
        "disclaimer": "Verified against local fictional SQLite sample records only. No live VAHAN or RTO database access.",
    }
