"""Standalone database & sample data initialization script."""
from pathlib import Path
import sys

BACKEND_ROOT = Path(__file__).resolve().parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.db.database import init_database
from app.utils.sample_generator import ensure_sample_images

if __name__ == "__main__":
    init_database()
    samples = ensure_sample_images()
    print(f"Database initialized successfully. Generated/verified {len(samples)} sample vehicle images.")
