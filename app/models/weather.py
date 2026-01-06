import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.location import Location


class WeatherObservation(Base, UUIDMixin, TimestampMixin):
    """Модель наблюдения за погодой"""

    __tablename__ = "weather_observations"

    location_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("locations.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    temperature_c: Mapped[float] = mapped_column(Float, nullable=False)
    humidity_percent: Mapped[float | None] = mapped_column(Float)
    pressure_hpa: Mapped[float | None] = mapped_column(Float)
    wind_speed_mps: Mapped[float | None] = mapped_column(Float)

    source: Mapped[str] = mapped_column(String(50), nullable=False)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    location: Mapped["Location"] = relationship(back_populates="weather_observation")

    __table_args__ = (
        Index("ix_weather_location_id", "location_id"),
        Index("ix_weather_fetched_at", "fetched_at"),
    )

    def __repr__(self) -> str:
        return f"<WeatherObservation(location_id={self.location_id}, temp={self.temperature_c})>"
