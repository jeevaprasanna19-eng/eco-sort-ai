"""Central, configurable settings. Every path can be overridden by an environment variable."""
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _path(env_name: str, default: Path) -> Path:
    return Path(os.getenv(env_name, str(default))).resolve()


FRONTEND_DIR = PROJECT_ROOT / "frontend"
UPLOAD_DIR = _path("ECOSORT_UPLOAD_DIR", PROJECT_ROOT / "uploads")
MODEL_PATH = _path("ECOSORT_MODEL_PATH", PROJECT_ROOT / "models" / "waste_classifier.keras")
CLASS_NAMES_PATH = _path("ECOSORT_CLASS_NAMES_PATH", PROJECT_ROOT / "models" / "class_names.json")
DATABASE_URL = os.getenv("ECOSORT_DATABASE_URL", f"sqlite:///{(PROJECT_ROOT / 'ecosort.db').as_posix()}")

MAX_UPLOAD_BYTES = int(os.getenv("ECOSORT_MAX_UPLOAD_MB", "5")) * 1024 * 1024
MAX_IMAGE_PIXELS = 40_000_000  # guards against decompression bombs
IMAGE_SIZE = (224, 224)
LOW_CONFIDENCE_THRESHOLD = 60.0  # percent

CORS_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "ECOSORT_CORS_ORIGINS",
        "http://127.0.0.1:8000,http://localhost:8000,http://127.0.0.1:5500,http://localhost:5500",
    ).split(",")
    if o.strip()
]
