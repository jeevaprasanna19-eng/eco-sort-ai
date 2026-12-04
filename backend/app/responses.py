"""One consistent JSON envelope for every API response."""
from typing import Any

from fastapi.responses import JSONResponse


def success(data: Any, message: str = "OK") -> dict:
    return {"success": True, "message": message, "data": data, "error": None}


def failure(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"success": False, "message": message, "data": None, "error": {"code": code}},
    )


class APIError(Exception):
    """Raise anywhere in a route to return a clean error response."""

    def __init__(self, status_code: int, code: str, message: str):
        super().__init__(message)
        self.status_code, self.code, self.message = status_code, code, message
