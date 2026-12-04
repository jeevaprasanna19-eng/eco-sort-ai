"""Database tables."""
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)  # stored as naive UTC


class User(Base):
    """Reserved for optional accounts. The app currently runs without login."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    predictions: Mapped[list["Prediction"]] = relationship(back_populates="user")


class Prediction(Base):
    """One classified image. Together these rows are the prediction history."""

    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    image_filename: Mapped[str] = mapped_column(String(255), nullable=False)  # original name, sanitised
    image_path: Mapped[str] = mapped_column(String(255), nullable=False)  # stored name inside uploads/
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)  # percent, 0-100
    top_predictions: Mapped[list] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)
    user: Mapped[User | None] = relationship(back_populates="predictions")

    def to_dict(self) -> dict:
        """Public representation. Never includes file system paths."""
        return {
            "id": self.id,
            "image_filename": self.image_filename,
            "image_url": f"/uploads/{self.image_path}",
            "category": self.category,
            "confidence": round(self.confidence, 2),
            "top_predictions": self.top_predictions,
            "created_at": self.created_at.isoformat(timespec="seconds") + "Z",
        }
