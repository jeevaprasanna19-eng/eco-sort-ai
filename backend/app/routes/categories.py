"""GET /api/categories"""
from fastapi import APIRouter

from ..category_data import CATEGORIES
from ..prediction import classifier
from ..responses import success

router = APIRouter(prefix="/api/categories", tags=["Categories"])


@router.get("")
def list_categories():
    status = classifier.status()
    supported = set(status["classes"])
    return success([
        {**c, "supported_by_model": (c["name"] in supported) if status["available"] else None}
        for c in CATEGORIES
    ])
