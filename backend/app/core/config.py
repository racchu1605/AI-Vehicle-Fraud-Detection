import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
ANNOTATED_DIR = DATA_DIR / "annotated"
CROPPED_DIR = DATA_DIR / "cropped"
WEIGHTS_DIR = BASE_DIR / "weights"
REPORTS_DIR = DATA_DIR / "reports"
DB_PATH = DATA_DIR / "traffic_system.db"

for directory in [DATA_DIR, UPLOAD_DIR, ANNOTATED_DIR, CROPPED_DIR, WEIGHTS_DIR, REPORTS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

JWT_SECRET = os.getenv("JWT_SECRET", "anpr-smart-traffic-blockchain-secret-2026-viva")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = 24

DEFAULT_SETTINGS = {
    "ocr_confidence_threshold": "0.65",
    "duplicate_window_minutes": "15",
    "yolo_confidence_threshold": "0.25",
    "yolo_weights_path": str(WEIGHTS_DIR / "license_plate_yolov8.pt"),
    "enable_ai_fallback": "true",
    "active_checkpoint": "NH-48 Electronic City Toll Plaza (Sim-01)",
}
