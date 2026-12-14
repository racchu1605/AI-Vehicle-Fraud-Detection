# AI-Powered Fraudulent Vehicle Number Plate Detection and Smart Traffic Management Using Deep Learning, Blockchain and Indian Vehicle Registration Records

> **100% Software-Based BTech Final-Year Major Project**
> No Arduino, IoT hardware, physical cameras, or external sensors. Uses local fictional sample Indian vehicle records stored in SQLite (no live government VAHAN or RTO database connection).

## Technology Stack

- **Frontend:** React.js 18 + Vite 5 + Recharts + Lucide Icons (Dark Navy Blue & White Theme)
- **Backend:** Python + FastAPI + Uvicorn + ReportLab + PyJWT
- **AI / Computer Vision:** YOLOv8 (`ultralytics`) + OpenCV (`opencv-python-headless`) + EasyOCR (`easyocr`) with documented deterministic OpenCV morphological & manual fallback
- **Database:** SQLite (`backend/data/traffic_system.db`)
- **Blockchain:** Persistent Python SHA-256 hash-linked ledger with Genesis Block and tamper detection

## Project Structure

```text
smart-traffic-anpr-blockchain/
├── backend/
│   ├── app/
│   │   ├── ai/detector.py              # YOLOv8 + OpenCV + EasyOCR pipeline + fallbacks
│   │   ├── api/                        # FastAPI routers (auth, vehicles, detection, blockchain, reports, dashboard)
│   │   ├── blockchain/ledger.py        # SHA-256 hash-linked blockchain & tamper detection
│   │   ├── core/                       # Configuration & JWT security
│   │   ├── db/database.py              # SQLite schema, sample records & genesis block
│   │   ├── models/schemas.py           # Pydantic schemas
│   │   ├── services/                   # Fraud engine, verification orchestrator, PDF/CSV report service
│   │   ├── utils/sample_generator.py   # Synthetic Indian vehicle & HSRP plate test generator
│   │   └── main.py                     # FastAPI application entrypoint
│   ├── tests/test_backend.py           # Automated pytest suite
│   ├── init_db.py                      # Standalone DB & sample generator script
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/                 # Layout, StatusBadge, VerificationDetailModal
│   │   ├── context/AuthContext.jsx     # Protected route & JWT auth provider
│   │   ├── pages/                      # Login, Dashboard, Detection, Verification, Fraud, Records, Monitoring, Blockchain, Reports, Settings
│   │   ├── services/api.js             # Fetch API client & protected file downloader
│   │   ├── App.jsx
│   │   ├── index.css
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
├── sample_data/
│   ├── indian_vehicles_sample.json
│   ├── indian_vehicles_sample.csv
│   └── images/                         # 7 auto-generated Indian HSRP plate test images
├── docs/
│   ├── ARCHITECTURE.md
│   ├── API_DOCUMENTATION.md
│   └── TESTING.md
└── README.md
```

## Exact Commands to Run on Windows (PowerShell)

### 1. Backend Setup & Execution

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe init_db.py
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```

Backend API Docs (Swagger UI): `http://127.0.0.1:8000/docs`

### 2. Frontend Setup & Execution

Open a second PowerShell terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend Application URL: `http://localhost:5173`

### 3. Default Administrator Login

- **Username:** `admin`
- **Password:** `Admin@2026`

## Key Features & Academic Safeguards

1. **AI Detection with Fallback:** Uses custom YOLOv8 weights if placed at `backend/weights/license_plate_yolov8.pt`, otherwise uses `yolov8n.pt` vehicle detection + OpenCV morphological license plate localization, or pure OpenCV fallback if offline.
2. **EasyOCR + Manual Correction:** Displays real OCR confidence and supports inline manual OCR correction + blockchain-logged re-verification.
3. **Uncertain OCR Policy:** Low-confidence OCR results (below configurable threshold, default `65%`) are routed to `MANUAL REVIEW` and are **never** classified as `FRAUD ALERT` based only on uncertain OCR.
4. **SHA-256 Blockchain Tamper Detection:** Every verification is hashed and linked to the previous block's SHA-256 digest. Includes a safe live tamper-detection demonstration in the Blockchain Explorer.
5. **PDF & CSV Reporting:** Export individual vehicle verification certificates (PDF), summary audit reports (PDF), and full CSV verification logs.
