"""Dashboard statistics, all computed from stored predictions."""
from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..category_data import CATEGORIES, CATEGORY_BY_NAME
from ..database import get_db
from ..models import Prediction, utcnow
from ..responses import success

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


def _counts(db: Session) -> dict[str, int]:
    rows = db.execute(select(Prediction.category, func.count(Prediction.id)).group_by(Prediction.category))
    return {category: count for category, count in rows}


def _recyclable_split(counts: dict[str, int]) -> tuple[int, int]:
    yes = sum(n for c, n in counts.items() if CATEGORY_BY_NAME.get(c, {}).get("recyclable"))
    return yes, sum(counts.values()) - yes


@router.get("/summary")
def summary(db: Session = Depends(get_db)):
    counts = _counts(db)
    total = sum(counts.values())
    highest = max(counts.values(), default=0)
    leaders = sorted(c for c, n in counts.items() if n == highest) if total else []
    average = db.scalar(select(func.avg(Prediction.confidence)))
    recyclable, non_recyclable = _recyclable_split(counts)
    return success({
        "total_predictions": total,
        "most_frequent_category": leaders[0] if leaders else None,
        "most_frequent_tied": leaders,
        "most_frequent_count": highest,
        "average_confidence": round(average, 2) if average is not None else None,
        "recyclable_count": recyclable,
        "non_recyclable_count": non_recyclable,
    })


@router.get("/distribution")
def distribution(db: Session = Depends(get_db)):
    counts = _counts(db)
    recyclable, non_recyclable = _recyclable_split(counts)
    return success({
        "categories": [
            {"category": c["name"], "count": counts.get(c["name"], 0), "color": c["color"], "recyclable": c["recyclable"]}
            for c in CATEGORIES
        ],
        "recyclability": {"recyclable": recyclable, "non_recyclable": non_recyclable},
    })


@router.get("/daily")
def daily(
    days: int = Query(14, ge=1, le=365),
    tz_offset: int = Query(0, ge=-840, le=840, description="Minutes ahead of UTC (IST = 330)"),
    db: Session = Depends(get_db),
):
    """Predictions per calendar day in the viewer's time zone, including empty days."""
    offset = timedelta(minutes=tz_offset)
    today = (utcnow() + offset).date()
    first = today - timedelta(days=days - 1)
    counts = {first + timedelta(days=i): 0 for i in range(days)}
    start_utc = utcnow() - timedelta(days=days + 1)
    for created in db.scalars(select(Prediction.created_at).where(Prediction.created_at >= start_utc)):
        day = (created + offset).date()
        if day in counts:
            counts[day] += 1
    return success([{"date": d.isoformat(), "count": n} for d, n in counts.items()])
