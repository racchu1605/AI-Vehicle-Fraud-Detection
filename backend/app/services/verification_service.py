import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.ai.detector import detect_and_extract_plate
from app.blockchain.ledger import append_verification_block, verify_chain_integrity
from app.db.database import get_connection, utc_now_iso
from app.services.fraud_engine import evaluate_vehicle_fraud, get_system_settings, normalize_registration


def _row_to_verification(row: Any, matched_vehicle: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    item = dict(row)
    try:
        item["reasons"] = json.loads(item.pop("reasons_json"))
    except Exception:
        item["reasons"] = []
    try:
        item["fraud_flags"] = json.loads(item.pop("fraud_flags_json"))
    except Exception:
        item["fraud_flags"] = {}
    if matched_vehicle is not None:
        item["matched_vehicle"] = matched_vehicle
    return item


def _lookup_vehicle(plate: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM vehicles WHERE registration_number = ?;",
            (normalize_registration(plate),),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def _save_verification_and_block(
    *,
    transaction_id: str,
    detected_plate: str,
    corrected_plate: Optional[str],
    final_plate: str,
    ocr_confidence: float,
    detection_confidence: float,
    ai_engine: str,
    ocr_engine: str,
    detection_mode: str,
    observed_vehicle_type: Optional[str],
    observed_colour: Optional[str],
    observed_manufacturer: Optional[str],
    checkpoint_name: str,
    fraud_eval: Dict[str, Any],
    original_image_path: Optional[str],
    annotated_image_path: Optional[str],
    cropped_plate_path: Optional[str],
    checked_by: str,
    event_type: str,
) -> Dict[str, Any]:
    now = utc_now_iso()
    reasons_json = json.dumps(fraud_eval["reasons"])
    flags_json = json.dumps(fraud_eval["fraud_flags"])

    block_payload = {
        "transaction_id": transaction_id,
        "detected_plate": detected_plate,
        "corrected_plate": corrected_plate,
        "final_plate": final_plate,
        "ocr_confidence": ocr_confidence,
        "detection_confidence": detection_confidence,
        "ai_engine": ai_engine,
        "ocr_engine": ocr_engine,
        "detection_mode": detection_mode,
        "checkpoint_name": checkpoint_name,
        "status": fraud_eval["status"],
        "reasons": fraud_eval["reasons"],
        "fraud_flags": fraud_eval["fraud_flags"],
        "checked_by": checked_by,
        "recorded_at": now,
    }

    block = append_verification_block(
        transaction_id=transaction_id,
        event_type=event_type,
        registration_number=final_plate,
        verification_status=fraud_eval["status"],
        payload=block_payload,
    )

    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO verifications (
                transaction_id, detected_plate, corrected_plate, final_plate,
                ocr_confidence, detection_confidence, ai_engine, ocr_engine,
                detection_mode, observed_vehicle_type, observed_colour,
                observed_manufacturer, checkpoint_name, status,
                reasons_json, fraud_flags_json, original_image_path,
                annotated_image_path, cropped_plate_path, block_index,
                block_hash, checked_by, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                transaction_id,
                detected_plate,
                corrected_plate,
                final_plate,
                ocr_confidence,
                detection_confidence,
                ai_engine,
                ocr_engine,
                detection_mode,
                observed_vehicle_type,
                observed_colour,
                observed_manufacturer,
                checkpoint_name,
                fraud_eval["status"],
                reasons_json,
                flags_json,
                original_image_path,
                annotated_image_path,
                cropped_plate_path,
                block["block_index"],
                block["current_hash"],
                checked_by,
                now,
            ),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM verifications WHERE transaction_id = ?;",
            (transaction_id,),
        ).fetchone()
    finally:
        conn.close()

    result = _row_to_verification(row, fraud_eval.get("matched_vehicle"))
    result["block"] = block
    result["format_check"] = fraud_eval.get("format_check")
    result["disclaimer"] = fraud_eval.get("disclaimer")
    return result


def process_image_detection(
    *,
    image_bytes: bytes,
    filename: str,
    checked_by: str,
    checkpoint_name: Optional[str] = None,
    observed_vehicle_type: Optional[str] = None,
    observed_colour: Optional[str] = None,
    observed_manufacturer: Optional[str] = None,
) -> Dict[str, Any]:
    settings = get_system_settings()
    yolo_conf = float(settings.get("yolo_confidence_threshold", "0.25"))
    weights_path = settings.get("yolo_weights_path")
    checkpoint = checkpoint_name or settings.get("active_checkpoint", "NH-48 Electronic City Toll Plaza (Sim-01)")

    ai_result = detect_and_extract_plate(
        image_bytes=image_bytes,
        original_filename=filename,
        yolo_conf_threshold=yolo_conf,
        weights_path=weights_path,
    )

    # Use explicit user-supplied attributes if provided, otherwise AI visual estimates
    has_user_obs = bool(
        (observed_vehicle_type and observed_vehicle_type.strip())
        or (observed_colour and observed_colour.strip())
        or (observed_manufacturer and observed_manufacturer.strip())
    )
    eff_type = observed_vehicle_type.strip() if (observed_vehicle_type and observed_vehicle_type.strip()) else ai_result.get("inferred_vehicle_type")
    eff_colour = observed_colour.strip() if (observed_colour and observed_colour.strip()) else ai_result.get("inferred_colour")

    fraud_eval = evaluate_vehicle_fraud(
        plate_text=ai_result["detected_plate"],
        ocr_confidence=ai_result["ocr_confidence"],
        checkpoint_name=checkpoint,
        observed_vehicle_type=eff_type,
        observed_colour=eff_colour,
        observed_manufacturer=observed_manufacturer,
        is_manual_or_corrected=False,
        observed_from_ai=not has_user_obs,
    )

    txn_id = f"TXN-{uuid.uuid4().hex[:10].upper()}"
    saved = _save_verification_and_block(
        transaction_id=txn_id,
        detected_plate=ai_result["detected_plate"],
        corrected_plate=None,
        final_plate=fraud_eval["normalized_plate"],
        ocr_confidence=ai_result["ocr_confidence"],
        detection_confidence=ai_result["detection_confidence"],
        ai_engine=ai_result["ai_engine"],
        ocr_engine=ai_result["ocr_engine"],
        detection_mode="UPLOAD_AI",
        observed_vehicle_type=eff_type,
        observed_colour=eff_colour,
        observed_manufacturer=observed_manufacturer,
        checkpoint_name=checkpoint,
        fraud_eval=fraud_eval,
        original_image_path=ai_result["original_image_url"],
        annotated_image_path=ai_result["annotated_image_url"],
        cropped_plate_path=ai_result["cropped_plate_url"],
        checked_by=checked_by,
        event_type="VEHICLE_VERIFICATION",
    )
    saved["ai_details"] = ai_result
    return saved


def process_manual_verification(
    *,
    registration_number: str,
    checked_by: str,
    checkpoint_name: Optional[str] = None,
    observed_vehicle_type: Optional[str] = None,
    observed_colour: Optional[str] = None,
    observed_manufacturer: Optional[str] = None,
    ocr_confidence: float = 1.0,
) -> Dict[str, Any]:
    settings = get_system_settings()
    checkpoint = checkpoint_name or settings.get("active_checkpoint", "NH-48 Electronic City Toll Plaza (Sim-01)")
    norm_plate = normalize_registration(registration_number)

    fraud_eval = evaluate_vehicle_fraud(
        plate_text=norm_plate,
        ocr_confidence=ocr_confidence,
        checkpoint_name=checkpoint,
        observed_vehicle_type=observed_vehicle_type,
        observed_colour=observed_colour,
        observed_manufacturer=observed_manufacturer,
        is_manual_or_corrected=True,
        observed_from_ai=False,
    )

    txn_id = f"TXN-{uuid.uuid4().hex[:10].upper()}"
    return _save_verification_and_block(
        transaction_id=txn_id,
        detected_plate=norm_plate,
        corrected_plate=None,
        final_plate=fraud_eval["normalized_plate"],
        ocr_confidence=ocr_confidence,
        detection_confidence=1.0,
        ai_engine="Manual-Operator-Entry",
        ocr_engine="Manual-Entry",
        detection_mode="MANUAL_VERIFICATION",
        observed_vehicle_type=observed_vehicle_type,
        observed_colour=observed_colour,
        observed_manufacturer=observed_manufacturer,
        checkpoint_name=checkpoint,
        fraud_eval=fraud_eval,
        original_image_path=None,
        annotated_image_path=None,
        cropped_plate_path=None,
        checked_by=checked_by,
        event_type="VEHICLE_VERIFICATION",
    )


def correct_ocr_and_reverify(
    *,
    original_transaction_id: str,
    corrected_plate: str,
    checked_by: str,
    checkpoint_name: Optional[str] = None,
    observed_vehicle_type: Optional[str] = None,
    observed_colour: Optional[str] = None,
    observed_manufacturer: Optional[str] = None,
) -> Dict[str, Any]:
    conn = get_connection()
    try:
        orig = conn.execute(
            "SELECT * FROM verifications WHERE transaction_id = ?;",
            (original_transaction_id,),
        ).fetchone()
    finally:
        conn.close()

    if not orig:
        raise ValueError(f"Verification record '{original_transaction_id}' not found.")

    norm_corrected = normalize_registration(corrected_plate)
    checkpoint = checkpoint_name or orig["checkpoint_name"]
    eff_type = observed_vehicle_type if observed_vehicle_type is not None else orig["observed_vehicle_type"]
    eff_colour = observed_colour if observed_colour is not None else orig["observed_colour"]
    eff_mfg = observed_manufacturer if observed_manufacturer is not None else orig["observed_manufacturer"]

    fraud_eval = evaluate_vehicle_fraud(
        plate_text=norm_corrected,
        ocr_confidence=1.0,
        checkpoint_name=checkpoint,
        observed_vehicle_type=eff_type,
        observed_colour=eff_colour,
        observed_manufacturer=eff_mfg,
        is_manual_or_corrected=True,
        observed_from_ai=False,
    )

    new_txn_id = f"TXN-{uuid.uuid4().hex[:10].upper()}"
    return _save_verification_and_block(
        transaction_id=new_txn_id,
        detected_plate=orig["detected_plate"],
        corrected_plate=norm_corrected,
        final_plate=fraud_eval["normalized_plate"],
        ocr_confidence=orig["ocr_confidence"],
        detection_confidence=orig["detection_confidence"],
        ai_engine=orig["ai_engine"],
        ocr_engine=f"{orig['ocr_engine']} + Human-Corrected",
        detection_mode="OCR_CORRECTION",
        observed_vehicle_type=eff_type,
        observed_colour=eff_colour,
        observed_manufacturer=eff_mfg,
        checkpoint_name=checkpoint,
        fraud_eval=fraud_eval,
        original_image_path=orig["original_image_path"],
        annotated_image_path=orig["annotated_image_path"],
        cropped_plate_path=orig["cropped_plate_path"],
        checked_by=checked_by,
        event_type="MANUAL_CORRECTION_REVERIFY",
    )


def list_verifications(
    *,
    status: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> Dict[str, Any]:
    conn = get_connection()
    try:
        where_clauses: List[str] = []
        params: List[Any] = []
        if status and status.upper() != "ALL":
            where_clauses.append("status = ?")
            params.append(status.upper())
        if search and search.strip():
            q = f"%{search.strip().upper()}%"
            where_clauses.append("(UPPER(final_plate) LIKE ? OR UPPER(transaction_id) LIKE ? OR UPPER(checkpoint_name) LIKE ?)")
            params.extend([q, q, q])

        where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""
        total = conn.execute(f"SELECT COUNT(*) FROM verifications {where_sql};", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM verifications {where_sql} ORDER BY id DESC LIMIT ? OFFSET ?;",
            [*params, limit, offset],
        ).fetchall()
        items = [_row_to_verification(r, _lookup_vehicle(r["final_plate"])) for r in rows]
        return {"total": total, "items": items}
    finally:
        conn.close()


def get_verification_by_id(transaction_id: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM verifications WHERE transaction_id = ?;",
            (transaction_id,),
        ).fetchone()
        if not row:
            return None
        return _row_to_verification(row, _lookup_vehicle(row["final_plate"]))
    finally:
        conn.close()


def get_dashboard_stats() -> Dict[str, Any]:
    conn = get_connection()
    try:
        total_checked = conn.execute("SELECT COUNT(*) FROM verifications;").fetchone()[0]
        status_rows = conn.execute(
            "SELECT status, COUNT(*) as cnt FROM verifications GROUP BY status;"
        ).fetchall()
        counts = {
            "VERIFIED": 0,
            "SUSPICIOUS": 0,
            "FRAUD ALERT": 0,
            "UNKNOWN": 0,
            "MANUAL REVIEW": 0,
        }
        for r in status_rows:
            if r["status"] in counts:
                counts[r["status"]] = int(r["cnt"])

        total_vehicles_db = conn.execute("SELECT COUNT(*) FROM vehicles;").fetchone()[0]
        recent_rows = conn.execute(
            "SELECT * FROM verifications ORDER BY id DESC LIMIT 10;"
        ).fetchall()
        alert_rows = conn.execute(
            "SELECT * FROM verifications WHERE status IN ('FRAUD ALERT', 'SUSPICIOUS') ORDER BY id DESC LIMIT 8;"
        ).fetchall()

        checkpoint_rows = conn.execute(
            """
            SELECT checkpoint_name,
                   COUNT(*) as total,
                   SUM(CASE WHEN status = 'VERIFIED' THEN 1 ELSE 0 END) as verified,
                   SUM(CASE WHEN status IN ('FRAUD ALERT', 'SUSPICIOUS') THEN 1 ELSE 0 END) as flagged
            FROM verifications
            GROUP BY checkpoint_name
            ORDER BY total DESC
            LIMIT 6;
            """
        ).fetchall()

        all_verifications = conn.execute(
            "SELECT created_at, status FROM verifications ORDER BY id ASC;"
        ).fetchall()
    finally:
        conn.close()

    # Aggregate timeline by date/hour bucket for Recharts
    timeline_map: Dict[str, Dict[str, Any]] = {}
    for r in all_verifications:
        try:
            dt = datetime.fromisoformat(r["created_at"])
            bucket = dt.astimezone(timezone.utc).strftime("%m-%d %H:00")
        except Exception:
            bucket = "Recent"
        if bucket not in timeline_map:
            timeline_map[bucket] = {
                "time": bucket,
                "total": 0,
                "verified": 0,
                "flagged": 0,
                "manual_review": 0,
            }
        timeline_map[bucket]["total"] += 1
        if r["status"] == "VERIFIED":
            timeline_map[bucket]["verified"] += 1
        elif r["status"] in {"FRAUD ALERT", "SUSPICIOUS"}:
            timeline_map[bucket]["flagged"] += 1
        elif r["status"] == "MANUAL REVIEW":
            timeline_map[bucket]["manual_review"] += 1

    chain_status = verify_chain_integrity()

    return {
        "summary": {
            "total_checked": total_checked,
            "verified": counts["VERIFIED"],
            "suspicious": counts["SUSPICIOUS"],
            "fraud_alerts": counts["FRAUD ALERT"],
            "unknown": counts["UNKNOWN"],
            "manual_review": counts["MANUAL REVIEW"],
            "total_registered_vehicles": total_vehicles_db,
        },
        "status_distribution": [
            {"name": "Verified", "value": counts["VERIFIED"], "status": "VERIFIED"},
            {"name": "Suspicious", "value": counts["SUSPICIOUS"], "status": "SUSPICIOUS"},
            {"name": "Fraud Alert", "value": counts["FRAUD ALERT"], "status": "FRAUD ALERT"},
            {"name": "Unknown", "value": counts["UNKNOWN"], "status": "UNKNOWN"},
            {"name": "Manual Review", "value": counts["MANUAL REVIEW"], "status": "MANUAL REVIEW"},
        ],
        "timeline": list(timeline_map.values())[-12:],
        "checkpoints": [dict(r) for r in checkpoint_rows],
        "recent_activity": [_row_to_verification(r, _lookup_vehicle(r["final_plate"])) for r in recent_rows],
        "fraud_alerts": [_row_to_verification(r, _lookup_vehicle(r["final_plate"])) for r in alert_rows],
        "blockchain": {
            "is_valid": chain_status["is_valid"],
            "total_blocks": chain_status["total_blocks"],
            "tampered_count": chain_status["tampered_count"],
        },
    }
