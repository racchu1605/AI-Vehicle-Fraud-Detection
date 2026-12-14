# System Architecture Documentation

## 1. High-Level Software Architecture

The system follows a decoupled three-tier web architecture built entirely in software:

```text
[React.js + Vite Frontend (Port 5173)]
        │  REST JSON / Multipart Image Upload / JWT Bearer
        ▼
[FastAPI Application Server (Port 8000)]
   ├── Auth & Security Layer (PyJWT + PBKDF2-HMAC-SHA256)
   ├── AI Pipeline (YOLOv8 + OpenCV + EasyOCR + Fallbacks)
   ├── Fraud Detection Engine (6-Rule Evaluation Matrix)
   ├── Report Generator (ReportLab PDF + CSV)
   └── SHA-256 Blockchain Ledger Service
        │
        ▼
[Local SQLite Database (backend/data/traffic_system.db)]
   ├── users
   ├── vehicles (Fictional Indian Sample Dataset)
   ├── verifications
   ├── blockchain_blocks (Genesis + Hash-Linked Verification Blocks)
   └── settings
```

## 2. AI Number Plate Detection & OCR Pipeline

1. **Image Ingestion:** Accepts `.jpg`, `.jpeg`, and `.png` images via `/api/detection/analyze` or built-in sample selector `/api/detection/analyze-sample/{filename}`.
2. **Stage 1 — Localization (`backend/app/ai/detector.py`):**
   - If `backend/weights/license_plate_yolov8.pt` exists, YOLOv8 directly predicts the license plate bounding box.
   - Otherwise, `yolov8n.pt` (COCO pretrained) detects the vehicle bounding box (`Car`, `Motorcycle`, `Bus`, `Truck`) and estimates dominant colour via HSV median analysis. OpenCV Blackhat + Sobel-X gradient + Canny rectangular contour scoring then locates the plate inside the vehicle ROI.
   - **Documented Fallback:** If YOLOv8 weights cannot be loaded (e.g., offline environment), the pipeline automatically switches to `OpenCV-Morphological-Fallback`, scanning the full frame for high-contrast rectangular plate candidates without crashing.
3. **Stage 2 — Preprocessing & OCR:**
   - Crops the plate region and builds two preprocessed variants: padded upscaled RGB (`2.5x`–`3.5x`) and CLAHE contrast-enhanced sharpened grayscale.
   - Runs `easyocr.Reader(['en'], gpu=False)`, filters out small HSRP `"IND"` strip tokens, orders multi-line plate tokens top-to-bottom / left-to-right, and normalizes alphanumeric text.
   - **Documented Fallback:** If EasyOCR cannot initialize, returns `Manual-OCR-Fallback` (`ocr_confidence = 0.0`) so the operator can enter/correct the plate manually.

## 3. Six-Rule Fraud Detection Matrix (`backend/app/services/fraud_engine.py`)

| Rule | Description | Outcome Impact |
| :--- | :--- | :--- |
| 1. OCR Confidence | Compares `ocr_confidence` against threshold (`0.65`) | Forces `MANUAL REVIEW` (never `FRAUD ALERT` on uncertain OCR alone) |
| 2. Indian Format Syntax | Validates State RTO (`AA00AA0000`) & Bharat Series (`00BH0000AA`) + valid RTO prefix | `FRAUD ALERT` if non-standard/invalid prefix |
| 3. Registry Lookup | Checks normalized plate against local SQLite `vehicles` table | `UNKNOWN` if valid syntax but absent |
| 4. Registration Status | Evaluates `ACTIVE`, `EXPIRED`, `SUSPENDED`, `BLACKLISTED` | `BLACKLISTED`/`SUSPENDED` -> `FRAUD ALERT`; `EXPIRED` -> `SUSPICIOUS` |
| 5. Duplicate Activity | Detects repeat scans within configurable window (`15` min) | Different checkpoint -> `FRAUD ALERT` (cloned plate); same checkpoint -> `SUSPICIOUS` |
| 6. Detail Mismatch | Compares observed type, colour, and manufacturer vs DB record | `FRAUD ALERT` on confirmed attribute mismatch |

## 4. SHA-256 Blockchain Ledger (`backend/app/blockchain/ledger.py`)

- **Genesis Block (`block_index = 0`):** Created automatically during DB initialization with `previous_hash = "0" * 64`.
- **Canonical Hashing:** Every verification transaction serializes `{block_index, timestamp, transaction_id, event_type, registration_number, verification_status, payload_json, previous_hash, nonce}` with sorted keys and computes a 64-character SHA-256 hex digest.
- **Tamper Detection:** `verify_chain_integrity()` walks Block `0..N` sequentially, verifying `previous_hash` linkage and recomputing every SHA-256 hash to pinpoint any altered SQLite row.
