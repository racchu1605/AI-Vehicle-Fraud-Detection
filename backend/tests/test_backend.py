import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.blockchain.ledger import restore_tamper_demo, simulate_tamper_demo, verify_chain_integrity
from app.db.database import get_connection, init_database
from app.main import app
from app.services.fraud_engine import evaluate_vehicle_fraud, validate_indian_plate_format


def get_auth_headers(client: TestClient) -> dict:
    resp = client.post("/api/auth/login", json={"username": "admin", "password": "Admin@2026"})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_and_auth():
    init_database()
    with TestClient(app) as client:
        res = client.get("/api/health")
        assert res.status_code == 200
        assert res.json()["status"] == "ok"

        # Protected route rejects unauthenticated calls
        unauth = client.get("/api/dashboard/stats")
        assert unauth.status_code == 401

        headers = get_auth_headers(client)
        me = client.get("/api/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["username"] == "admin"


def test_indian_plate_format_and_fraud_rules():
    init_database()
    assert validate_indian_plate_format("KA01AB1234")["is_valid"] is True
    assert validate_indian_plate_format("23BH4512AA")["is_valid"] is True
    assert validate_indian_plate_format("XX99ZZ0000")["is_valid"] is False
    assert validate_indian_plate_format("BAD123")["is_valid"] is False

    # Low OCR confidence NEVER returns FRAUD ALERT even on blacklisted plate
    low_ocr = evaluate_vehicle_fraud(
        plate_text="UP16PQ2468",
        ocr_confidence=0.32,
        checkpoint_name="Test-Plaza",
        is_manual_or_corrected=False,
    )
    assert low_ocr["status"] == "MANUAL REVIEW"
    assert low_ocr["fraud_flags"]["low_ocr_confidence"] is True

    # Blacklisted high-confidence plate -> FRAUD ALERT
    blacklisted = evaluate_vehicle_fraud(
        plate_text="UP16PQ2468",
        ocr_confidence=0.95,
        checkpoint_name="Test-Plaza",
        is_manual_or_corrected=True,
    )
    assert blacklisted["status"] == "FRAUD ALERT"
    assert blacklisted["fraud_flags"]["inactive_registration"] is True

    # Expired plate -> SUSPICIOUS
    expired = evaluate_vehicle_fraud(
        plate_text="GJ01KL8899",
        ocr_confidence=0.94,
        checkpoint_name="Test-Plaza",
        is_manual_or_corrected=True,
    )
    assert expired["status"] == "SUSPICIOUS"

    # Unknown valid plate -> UNKNOWN
    unknown = evaluate_vehicle_fraud(
        plate_text="KA09ZZ9999",
        ocr_confidence=0.94,
        checkpoint_name="Test-Plaza",
        is_manual_or_corrected=True,
    )
    assert unknown["status"] == "UNKNOWN"
    assert unknown["fraud_flags"]["unknown_plate"] is True


def test_end_to_end_verification_blockchain_tamper_and_reports():
    init_database()
    with TestClient(app) as client:
        headers = get_auth_headers(client)

        # Manual verification of active vehicle -> VERIFIED (or SUSPICIOUS if repeated in same window)
        res = client.post(
            "/api/detection/manual-verify",
            headers=headers,
            json={
                "registration_number": "KL07UV9753",
                "checkpoint_name": "Test-Gate-A",
                "observed_vehicle_type": "SUV",
                "observed_colour": "White",
            },
        )
        assert res.status_code == 200, res.text
        data = res.json()
        txn_id = data["transaction_id"]
        assert data["final_plate"] == "KL07UV9753"
        assert data["block_index"] >= 1
        assert len(data["block_hash"]) == 64

        # Verify detail mismatch triggers FRAUD ALERT
        mismatch = client.post(
            "/api/detection/manual-verify",
            headers=headers,
            json={
                "registration_number": "TS07EF3456",
                "checkpoint_name": "Test-Gate-B",
                "observed_vehicle_type": "Truck",
                "observed_colour": "Red",
            },
        )
        assert mismatch.status_code == 200
        assert mismatch.json()["status"] == "FRAUD ALERT"
        assert mismatch.json()["fraud_flags"]["detail_mismatch"] is True

        # Blockchain integrity valid before tamper
        chain = verify_chain_integrity()
        assert chain["is_valid"] is True

        # Simulate tamper on block #1 -> detects tampering
        tamper_res = simulate_tamper_demo(block_index=1, fake_status="TAMPERED_STATUS")
        assert tamper_res["is_valid"] is False
        assert tamper_res["tampered_count"] >= 1

        # Restore demo tamper -> valid again
        restored = restore_tamper_demo()
        assert restored["is_valid"] is True

        # Sample AI image detection pipeline end-to-end
        samples = client.get("/api/detection/samples", headers=headers).json()["samples"]
        assert len(samples) >= 5
        ai_res = client.post(
            f"/api/detection/analyze-sample/{samples[0]['filename']}",
            headers=headers,
        )
        assert ai_res.status_code == 200, ai_res.text
        ai_data = ai_res.json()
        assert ai_data["annotated_image_path"] is not None
        assert ai_data["cropped_plate_path"] is not None

        # OCR correction re-verification
        corr = client.post(
            f"/api/detection/correct/{ai_data['transaction_id']}",
            headers=headers,
            json={"corrected_plate": "KA01AB1234"},
        )
        assert corr.status_code == 200
        assert corr.json()["final_plate"] == "KA01AB1234"

        # Reports (CSV, individual PDF, summary PDF)
        csv_resp = client.get("/api/reports/csv", headers=headers)
        assert csv_resp.status_code == 200
        assert "Transaction ID" in csv_resp.text

        pdf_ind = client.get(f"/api/reports/pdf/{txn_id}", headers=headers)
        assert pdf_ind.status_code == 200
        assert pdf_ind.content.startswith(b"%PDF")

        pdf_sum = client.get("/api/reports/pdf/summary", headers=headers)
        assert pdf_sum.status_code == 200
        assert pdf_sum.content.startswith(b"%PDF")
