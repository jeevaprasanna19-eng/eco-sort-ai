"""POST /api/predict"""
import logging
import re
import uuid
from pathlib import PurePosixPath

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .. import config
from ..category_data import CATEGORY_BY_NAME
from ..database import get_db
from ..models import Prediction
from ..prediction import InvalidImageError, ModelUnavailableError, classifier, open_validated_image
from ..responses import APIError, success

router = APIRouter(prefix="/api", tags=["Prediction"])
logger = logging.getLogger("ecosort")
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def clean_filename(name: str | None) -> str:
    """Keep only a harmless display name. It is never used as a path on disk."""
    base = PurePosixPath((name or "image").replace("\\", "/")).name
    base = re.sub(r"[^\w.\- ]", "_", base).strip(" .")
    if len(base) > 100:
        suffix = PurePosixPath(base).suffix[:10]
        base = base[: 100 - len(suffix)] + suffix
    return base or "image"


def prediction_payload(row: Prediction) -> dict:
    """History row plus category guidance and a low-confidence flag."""
    return {
        **row.to_dict(),
        "info": CATEGORY_BY_NAME.get(row.category),
        "low_confidence": row.confidence < config.LOW_CONFIDENCE_THRESHOLD,
    }


# A plain (non-async) function so FastAPI runs the CPU-heavy work in a thread pool.
@router.post("/predict", status_code=201)
def predict(file: UploadFile = File(...), db: Session = Depends(get_db)):
    filename = clean_filename(file.filename)
    if PurePosixPath(filename).suffix.lower() not in ALLOWED_EXTENSIONS:
        raise APIError(415, "unsupported_type", "Only JPG, JPEG and PNG files are allowed.")

    data = file.file.read(config.MAX_UPLOAD_BYTES + 1)
    if not data:
        raise APIError(400, "empty_file", "The uploaded file is empty.")
    if len(data) > config.MAX_UPLOAD_BYTES:
        limit = config.MAX_UPLOAD_BYTES // (1024 * 1024)
        raise APIError(413, "file_too_large", f"The image is larger than {limit} MB.")

    try:
        image, extension = open_validated_image(data)
        result = classifier.predict(image)
    except InvalidImageError as exc:
        raise APIError(400, "invalid_image", str(exc)) from exc
    except ModelUnavailableError as exc:
        raise APIError(503, "model_unavailable", str(exc)) from exc

    # Save a re-encoded copy: this drops metadata (including GPS) and any appended payload.
    stored_name = f"{uuid.uuid4().hex}{extension}"
    destination = config.UPLOAD_DIR / stored_name
    try:
        image.thumbnail((1280, 1280))
        image.save(destination)
        row = Prediction(image_filename=filename, image_path=stored_name, **result)
        db.add(row)
        db.commit()
    except (OSError, SQLAlchemyError) as exc:
        db.rollback()
        destination.unlink(missing_ok=True)
        logger.exception("Could not save prediction")
        raise APIError(500, "save_failed", "The prediction could not be saved. Please try again.") from exc

    return success(prediction_payload(row), "Image classified.")
