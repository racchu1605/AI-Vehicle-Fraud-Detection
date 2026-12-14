import json
from typing import Any, Dict, List, Optional

from app.db.database import compute_block_hash, get_connection, utc_now_iso


def append_verification_block(
    transaction_id: str,
    event_type: str,
    registration_number: str,
    verification_status: str,
    payload: Dict[str, Any],
) -> Dict[str, Any]:
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE;")
        last_row = conn.execute(
            "SELECT block_index, current_hash FROM blockchain_blocks ORDER BY block_index DESC LIMIT 1;"
        ).fetchone()

        if last_row is None:
            next_index = 0
            previous_hash = "0" * 64
        else:
            next_index = int(last_row["block_index"]) + 1
            previous_hash = str(last_row["current_hash"])

        timestamp = utc_now_iso()
        payload_json = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        nonce = 0
        current_hash = compute_block_hash(
            block_index=next_index,
            timestamp=timestamp,
            transaction_id=transaction_id,
            event_type=event_type,
            registration_number=registration_number,
            verification_status=verification_status,
            payload_json=payload_json,
            previous_hash=previous_hash,
            nonce=nonce,
        )

        conn.execute(
            """
            INSERT INTO blockchain_blocks (
                block_index, timestamp, transaction_id, event_type,
                registration_number, verification_status, payload_json,
                previous_hash, current_hash, nonce
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                next_index,
                timestamp,
                transaction_id,
                event_type,
                registration_number,
                verification_status,
                payload_json,
                previous_hash,
                current_hash,
                nonce,
            ),
        )
        conn.commit()
        return {
            "block_index": next_index,
            "timestamp": timestamp,
            "transaction_id": transaction_id,
            "event_type": event_type,
            "registration_number": registration_number,
            "verification_status": verification_status,
            "payload": payload,
            "previous_hash": previous_hash,
            "current_hash": current_hash,
            "nonce": nonce,
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _format_block_row(row: Any) -> Dict[str, Any]:
    item = dict(row)
    try:
        item["payload"] = json.loads(item["payload_json"])
    except json.JSONDecodeError:
        item["payload"] = {"raw": item["payload_json"]}
    return item


def get_blockchain_history(limit: int = 100, offset: int = 0, order: str = "desc") -> Dict[str, Any]:
    conn = get_connection()
    try:
        total = conn.execute("SELECT COUNT(*) FROM blockchain_blocks;").fetchone()[0]
        order_sql = "DESC" if order.lower() == "desc" else "ASC"
        rows = conn.execute(
            f"SELECT * FROM blockchain_blocks ORDER BY block_index {order_sql} LIMIT ? OFFSET ?;",
            (limit, offset),
        ).fetchall()
        blocks = [_format_block_row(r) for r in rows]
        return {"total": total, "blocks": blocks}
    finally:
        conn.close()


def get_block_by_index(block_index: int) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM blockchain_blocks WHERE block_index = ?;",
            (block_index,),
        ).fetchone()
        return _format_block_row(row) if row else None
    finally:
        conn.close()


def verify_chain_integrity() -> Dict[str, Any]:
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM blockchain_blocks ORDER BY block_index ASC;"
        ).fetchall()

        total_blocks = len(rows)
        tampered_blocks: List[Dict[str, Any]] = []
        prev_hash_expected = "0" * 64

        for idx, row in enumerate(rows):
            block_index = int(row["block_index"])
            recomputed_hash = compute_block_hash(
                block_index=block_index,
                timestamp=row["timestamp"],
                transaction_id=row["transaction_id"],
                event_type=row["event_type"],
                registration_number=row["registration_number"],
                verification_status=row["verification_status"],
                payload_json=row["payload_json"],
                previous_hash=row["previous_hash"],
                nonce=int(row["nonce"]),
            )

            issues: List[str] = []
            if block_index != idx:
                issues.append(f"Sequence mismatch: expected index {idx}, found {block_index}")
            if row["previous_hash"] != prev_hash_expected:
                issues.append(
                    f"Broken previous_hash link: expected {prev_hash_expected[:16]}..., found {row['previous_hash'][:16]}..."
                )
            if recomputed_hash != row["current_hash"]:
                issues.append(
                    f"SHA-256 hash mismatch: stored {row['current_hash'][:16]}..., recomputed {recomputed_hash[:16]}..."
                )

            if issues:
                tampered_blocks.append(
                    {
                        "block_index": block_index,
                        "transaction_id": row["transaction_id"],
                        "registration_number": row["registration_number"],
                        "stored_hash": row["current_hash"],
                        "recomputed_hash": recomputed_hash,
                        "issues": issues,
                    }
                )

            prev_hash_expected = row["current_hash"]

        has_demo_backup = (
            conn.execute("SELECT 1 FROM settings WHERE key = 'tamper_demo_backup';").fetchone()
            is not None
        )

        return {
            "is_valid": len(tampered_blocks) == 0,
            "total_blocks": total_blocks,
            "verified_blocks": total_blocks - len(tampered_blocks),
            "tampered_count": len(tampered_blocks),
            "tampered_blocks": tampered_blocks,
            "checked_at": utc_now_iso(),
            "demo_tamper_active": has_demo_backup,
        }
    finally:
        conn.close()


def simulate_tamper_demo(block_index: int, fake_status: str, fake_plate: Optional[str] = None) -> Dict[str, Any]:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM blockchain_blocks WHERE block_index = ?;",
            (block_index,),
        ).fetchone()
        if not row:
            raise ValueError(f"Block #{block_index} does not exist.")
        if block_index == 0:
            raise ValueError("Cannot tamper Genesis Block #0 in demo mode; select Block #1 or higher.")

        existing_backup = conn.execute(
            "SELECT value FROM settings WHERE key = 'tamper_demo_backup';"
        ).fetchone()
        if existing_backup is None:
            backup = {
                "block_index": block_index,
                "registration_number": row["registration_number"],
                "verification_status": row["verification_status"],
            }
            conn.execute(
                "INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?);",
                ("tamper_demo_backup", json.dumps(backup), utc_now_iso()),
            )

        new_plate = fake_plate.strip().upper() if fake_plate else row["registration_number"]
        conn.execute(
            """
            UPDATE blockchain_blocks
            SET verification_status = ?, registration_number = ?
            WHERE block_index = ?;
            """,
            (fake_status, new_plate, block_index),
        )
        conn.commit()
    finally:
        conn.close()
    return verify_chain_integrity()


def restore_tamper_demo() -> Dict[str, Any]:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT value FROM settings WHERE key = 'tamper_demo_backup';"
        ).fetchone()
        if row:
            backup = json.loads(row["value"])
            conn.execute(
                """
                UPDATE blockchain_blocks
                SET verification_status = ?, registration_number = ?
                WHERE block_index = ?;
                """,
                (
                    backup["verification_status"],
                    backup["registration_number"],
                    backup["block_index"],
                ),
            )
            conn.execute("DELETE FROM settings WHERE key = 'tamper_demo_backup';")
            conn.commit()
    finally:
        conn.close()
    return verify_chain_integrity()
