"""History listing, details and deletion."""
import logging
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..models import Prediction
from ..responses import APIError, success
from .predict import prediction_payload

router = APIRouter(prefix="/api/history", tags=["History"])
logger = logging.getLogger("ecosort")


def _get_or_404(db: Session, prediction_id: int) -> Prediction:
    row = db.get(Prediction, prediction_id) if 0 < prediction_id < 2**63 else None
    if row is None:
        raise APIError(404, "not_found", "That prediction does not exist.")
    return row


@router.get("")
def list_history(
    category: str | None = None,
    sort: Literal["newest", "oldest"] = "newest",
    page: int = Query(1, ge=1, le=1_000_000),
    page_size: int = Query(12, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = select(Prediction)
    count_query = select(func.count(Prediction.id))
    if category:
        query = query.where(Prediction.category == category)
        count_query = count_query.where(Prediction.category == category)
    if sort == "newest":
        query = query.order_by(Prediction.created_at.desc(), Prediction.id.desc())
    else:
        query = query.order_by(Prediction.created_at.asc(), Prediction.id.asc())
    total = db.scalar(count_query)
    rows = db.scalars(query.offset((page - 1) * page_size).limit(page_size)).all()
    return success({"items": [r.to_dict() for r in rows], "total": total, "page": page, "page_size": page_size})


@router.get("/{prediction_id}")
def get_prediction(prediction_id: int, db: Session = Depends(get_db)):
    return success(prediction_payload(_get_or_404(db, prediction_id)))


@router.delete("/{prediction_id}")
def delete_prediction(prediction_id: int, db: Session = Depends(get_db)):
    row = _get_or_404(db, prediction_id)
    image_file = config.UPLOAD_DIR / row.image_path
    db.delete(row)
    db.commit()
    try:
        if image_file.resolve().parent == config.UPLOAD_DIR:
            image_file.unlink(missing_ok=True)
    except OSError:
        logger.warning("Could not remove image for deleted prediction %s", prediction_id)
    return success({"id": prediction_id}, "Prediction deleted.")
