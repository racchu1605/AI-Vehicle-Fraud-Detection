# AI-Powered Fraudulent Vehicle Number Plate Detection and Smart Traffic Management Using Deep Learning, Blockchain and Indian Vehicle Registration Records

> **100% Software-Based BTech Final-Year Major Project**
> No Arduino, IoT hardware, physical cameras, or external sensors. Uses local fictional sample Indian vehicle records stored in SQLite (no live government VAHAN or RTO database connection).

## Technology Stack

- **Frontend:** React.js 18 + Vite 5 + Recharts + Lucide Icons
- **Backend:** Python + FastAPI + Uvicorn + ReportLab + PyJWT
- **AI / Computer Vision:** YOLOv8 + OpenCV + EasyOCR
- **Database:** SQLite
- **Blockchain:** Persistent Python SHA-256 hash-linked ledger with Genesis Block and tamper detection

## Project Structure

- `backend/` – FastAPI backend, AI detection, APIs, blockchain and database.
- `frontend/` – React application and dashboard.
- `sample_data/` – Synthetic Indian vehicle records and sample number plate images.
- `docs/` – Architecture, API documentation and testing guides.
- `README.md` – Project documentation.

## Run the Project on Windows

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe init_db.py
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```

Backend API documentation: http://127.0.0.1:8000/docs

### Frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5173

## Default Administrator Login

- Username: `admin`
- Password: `Admin@2026`

Change the demo password before any public deployment.

## Key Features

1. AI-based vehicle and number plate detection.
2. Number plate text recognition using EasyOCR.
3. Vehicle record verification using synthetic Indian vehicle records.
4. Fraud detection and manual review for uncertain OCR results.
5. SHA-256 blockchain-based verification records.
6. Traffic monitoring dashboard.
7. PDF and CSV report generation.

## Academic Scope

This is a software-based academic prototype. It uses synthetic vehicle records and does not connect to live government VAHAN or RTO databases.
