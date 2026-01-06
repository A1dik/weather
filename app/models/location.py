from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Float, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.weather import WeatherObservation


class Location(Base, UUIDMixin, TimestampMixin):
    """Модель локации для мониторинга погоды"""

    __tablename__ = "locations"

    city: Mapped[str] = mapped_column(String(100), nullable=False)
    country: Mapped[str] = mapped_column(String(100), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    timezone: Mapped[str | None] = mapped_column(String(50))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    weather_observation: Mapped["WeatherObservation"] = relationship(
        back_populates="location",
        uselist=False,
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint("city", "country", name="uq_city_country"),
        Index("ix_location_is_active", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<Location(city={self.city}, country={self.country})>"
