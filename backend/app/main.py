from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api import auth, blockchain, dashboard, detection, reports, vehicles
from app.core.config import DATA_DIR
from app.db.database import init_database
from app.utils.sample_generator import SAMPLE_IMAGES_DIR, ensure_sample_images


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_database()
    ensure_sample_images()
    yield


app = FastAPI(
    title="AI-Powered Fraudulent Vehicle Number Plate Detection & Smart Traffic Management API",
    description=(
        "100% Software-Based BTech Major Project Backend: YOLOv8 + OpenCV + EasyOCR + "
        "SQLite Fictional Indian Vehicle Records + SHA-256 Hash-Linked Blockchain."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SAMPLE_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=str(DATA_DIR)), name="media")
app.mount("/sample-images", StaticFiles(directory=str(SAMPLE_IMAGES_DIR)), name="sample_images")

app.include_router(auth.router)
app.include_router(vehicles.router)
app.include_router(detection.router)
app.include_router(blockchain.router)
app.include_router(reports.router)
app.include_router(dashboard.router)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "service": "Smart Traffic ANPR & Blockchain Backend",
        "mode": "100% Software Simulation (No Hardware/IoT/Live RTO)",
    }
