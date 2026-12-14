# Testing Documentation

## 1. Automated Backend Test Suite (`pytest`)

Run all backend unit and end-to-end integration tests:

```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```

### Covered Test Cases (`backend/tests/test_backend.py`)
1. **`test_health_and_auth`**
   - Verifies `/api/health` returns `200 OK`.
   - Verifies protected routes reject unauthenticated requests (`401 Unauthorized`).
   - Verifies `/api/auth/login` with `admin` / `Admin@2026` issues a valid JWT and `/api/auth/me` returns admin profile.
2. **`test_indian_plate_format_and_fraud_rules`**
   - Validates standard Indian state RTO (`KA01AB1234`) and Bharat Series (`23BH4512AA`) syntax.
   - Rejects invalid state prefixes (`XX99ZZ0000`) and malformed plates (`BAD123`).
   - Confirms low OCR confidence (`0.32`) routes even a blacklisted plate to `MANUAL REVIEW` (never `FRAUD ALERT` solely on uncertain OCR).
   - Confirms `BLACKLISTED` -> `FRAUD ALERT`, `EXPIRED` -> `SUSPICIOUS`, valid unregistered plate -> `UNKNOWN`.
3. **`test_end_to_end_verification_blockchain_tamper_and_reports`**
   - Executes manual verification and verifies SHA-256 block creation (`64`-char hash).
   - Tests vehicle attribute mismatch (`detail_mismatch` -> `FRAUD ALERT`).
   - Verifies SHA-256 blockchain tamper detection (`simulate_tamper_demo` -> `is_valid == False`, `restore_tamper_demo` -> `is_valid == True`).
   - Runs AI detection (`YOLOv8` + `OpenCV` + `EasyOCR`) on generated sample vehicle images and verifies annotated + cropped output images exist.
   - Tests OCR correction re-verification (`/api/detection/correct/{transaction_id}`).
   - Verifies CSV export, individual PDF certificate (`%PDF`), and summary audit PDF (`%PDF`).

## 2. Frontend Production Build Verification

```powershell
cd frontend
npm run build
```

Confirms all 10 React pages, Recharts visualizations, and routing compile with zero bundling errors.

## 3. Live End-to-End Viva Demo Checklist

1. Sign in at `http://localhost:5173/login` (`admin` / `Admin@2026`).
2. Open **Vehicle Detection**, test `KA01AB1234` (Verified), `UP16PQ2468` (Fraud Alert), and `sample_low_confidence_blur.jpg` (Manual Review), then demonstrate **Manual OCR Correction** (`DL04CA9012`).
3. Open **Vehicle Verification** and test a detail mismatch (e.g., `KA01AB1234` with Observed Type `Truck` -> `FRAUD ALERT`).
4. Open **Blockchain Explorer**, click **Verify Chain Integrity**, run **Simulate DB Tamper** on Block #1 to prove tamper detection, then click **Restore Valid Demo Chain**.
5. Open **Reports & Exports**, inspect an individual report modal, and download both PDF and CSV exports.
