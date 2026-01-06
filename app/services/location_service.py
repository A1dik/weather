import uuid

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import LocationAlreadyExistsError, LocationNotFoundError
from app.models.audit_log import LogAction, LogEntity, LogLevel
from app.models.location import Location
from app.schemas.location import LocationCreate, LocationUpdate
from app.services.audit_service import AuditService


class LocationService:
    """Сервис для работы с локациями"""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.audit_service = AuditService(session)

    async def create_location(self, data: LocationCreate) -> Location:
        """Создание новой локации"""
        location = Location(
            city=data.city,
            country=data.country,
            latitude=data.latitude,
            longitude=data.longitude,
            timezone=data.timezone,
            is_active=data.is_active,
        )

        self.session.add(location)

        try:
            await self.session.commit()
        except IntegrityError as e:
            await self.session.rollback()
            raise LocationAlreadyExistsError(
                f"Локация {data.city}, {data.country} уже существует"
            ) from e

        await self.session.refresh(location)

        await self.audit_service.write_log(
            action=LogAction.CREATE,
            entity=LogEntity.LOCATION,
            level=LogLevel.INFO,
            message=f"Создана локация {location.city}, {location.country}",
            entity_id=location.id,
            meta={"latitude": location.latitude, "longitude": location.longitude},
        )

        return location

    async def get_location_by_id(self, location_id: uuid.UUID) -> Location:
        """Получение локации по ID"""
        result = await self.session.execute(
            select(Location).where(Location.id == location_id)
        )
        location = result.scalar_one_or_none()

        if not location:
            raise LocationNotFoundError(f"Локация с ID {location_id} не найдена")

        return location

    async def get_locations(
        self,
        is_active: bool | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> tuple[list[Location], int]:
        """Получение списка локаций с пагинацией"""
        query = select(Location)

        if is_active is not None:
            query = query.where(Location.is_active == is_active)

        total_result = await self.session.execute(
            select(func.count()).select_from(query.subquery())
        )
        total = total_result.scalar_one()

        query = query.order_by(Location.created_at.desc())
        query = query.offset(skip).limit(limit)

        result = await self.session.execute(query)
        locations = list(result.scalars().all())

        return locations, total

    async def update_location(
        self, location_id: uuid.UUID, data: LocationUpdate
    ) -> Location:
        """Обновление локации"""
        location = await self.get_location_by_id(location_id)

        changes = {}
        if data.is_active is not None and data.is_active != location.is_active:
            changes["is_active"] = {"old": location.is_active, "new": data.is_active}
            location.is_active = data.is_active

        if data.timezone is not None and data.timezone != location.timezone:
            changes["timezone"] = {"old": location.timezone, "new": data.timezone}
            location.timezone = data.timezone

        if changes:
            await self.session.commit()
            await self.session.refresh(location)

            await self.audit_service.write_log(
                action=LogAction.UPDATE,
                entity=LogEntity.LOCATION,
                level=LogLevel.INFO,
                message=f"Обновлена локация {location.city}, {location.country}",
                entity_id=location.id,
                meta={"changes": changes},
            )

        return location

    async def delete_location(self, location_id: uuid.UUID) -> None:
        """Удаление локации"""
        location = await self.get_location_by_id(location_id)

        await self.session.delete(location)
        await self.session.commit()

        await self.audit_service.write_log(
            action=LogAction.DELETE,
            entity=LogEntity.LOCATION,
            level=LogLevel.INFO,
            message=f"Удалена локация {location.city}, {location.country}",
            entity_id=location_id,
            meta=None,
        )
