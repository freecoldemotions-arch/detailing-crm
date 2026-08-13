"""Сервис записей: создание, жизненный цикл статусов, перенос, фильтры списков.

EXCLUDE constraint `no_master_overlap` в БД защищает от пересечений активных
слотов одного мастера. Сервис ловит IntegrityError → SlotConflict, чтобы
роутеры могли вернуть 409 без знания деталей БД.
"""

from datetime import date, datetime, time, timezone

from sqlalchemy import and_, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.pagination import Page, paginate
from src.models.appointment import Appointment
from src.schemas.appointment import (
    AppointmentCancelSchema,
    AppointmentCompleteSchema,
    AppointmentCreateSchema,
    AppointmentRescheduleSchema,
)


class SlotConflict(Exception):
    def __init__(self, master_id: int, start: datetime, end: datetime):
        self.master_id = master_id
        self.start = start
        self.end = end
        super().__init__(f"master {master_id} is busy at {start}–{end}")


class IllegalStatusTransition(Exception):
    pass


class AppointmentNotFound(LookupError):
    pass


class AppointmentForbidden(PermissionError):
    pass


def _is_overlap_violation(exc: IntegrityError) -> bool:
    return "no_master_overlap" in str(exc.orig)


class AppointmentService:
    def __init__(self, session: AsyncSession):
        self.session = session

    # ---- create ----------------------------------------------------------

    async def create(
        self, data: AppointmentCreateSchema, created_by: int
    ) -> Appointment:
        appt = Appointment(
            **data.model_dump(),
            created_by=created_by,
            status="scheduled",
        )
        self.session.add(appt)
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            if _is_overlap_violation(exc):
                raise SlotConflict(
                    data.master_id, data.start_datetime, data.end_datetime
                ) from exc
            raise
        await self.session.refresh(appt)
        return appt

    # ---- lifecycle -------------------------------------------------------

    async def _get_or_404(self, appt_id: int) -> Appointment:
        appt = await self.session.get(Appointment, appt_id)
        if appt is None:
            raise AppointmentNotFound(f"appointment {appt_id} not found")
        return appt

    @staticmethod
    def _check_owner(appt: Appointment, user_id: int, is_admin: bool) -> None:
        if not is_admin and appt.master_id != user_id:
            raise AppointmentForbidden("not your appointment")

    async def start(
        self, appt_id: int, user_id: int, is_admin: bool
    ) -> Appointment:
        appt = await self._get_or_404(appt_id)
        self._check_owner(appt, user_id, is_admin)
        if appt.status != "scheduled":
            raise IllegalStatusTransition(f"cannot start from {appt.status}")
        appt.status = "in_progress"
        appt.started_at = datetime.now(timezone.utc)
        await self.session.commit()
        await self.session.refresh(appt)
        return appt

    async def complete(
        self,
        appt_id: int,
        data: AppointmentCompleteSchema,
        user_id: int,
        is_admin: bool,
    ) -> Appointment:
        appt = await self._get_or_404(appt_id)
        self._check_owner(appt, user_id, is_admin)
        if appt.status != "in_progress":
            raise IllegalStatusTransition(f"cannot complete from {appt.status}")
        appt.status = "completed"
        appt.actual_price = data.actual_price
        if data.notes is not None:
            appt.notes = data.notes
        appt.completed_at = datetime.now(timezone.utc)
        await self.session.commit()
        await self.session.refresh(appt)
        return appt

    async def cancel(
        self,
        appt_id: int,
        data: AppointmentCancelSchema,
        user_id: int,
        is_admin: bool,
    ) -> Appointment:
        appt = await self._get_or_404(appt_id)
        self._check_owner(appt, user_id, is_admin)
        if appt.status in ("completed", "cancelled"):
            raise IllegalStatusTransition(f"cannot cancel from {appt.status}")
        appt.status = "cancelled"
        appt.cancel_reason = data.reason
        appt.cancelled_at = datetime.now(timezone.utc)
        await self.session.commit()
        await self.session.refresh(appt)
        return appt

    async def reschedule(
        self,
        appt_id: int,
        data: AppointmentRescheduleSchema,
        user_id: int,
        is_admin: bool,
    ) -> Appointment:
        appt = await self._get_or_404(appt_id)
        self._check_owner(appt, user_id, is_admin)
        if appt.status != "scheduled":
            raise IllegalStatusTransition(f"cannot reschedule from {appt.status}")
        appt.start_datetime = data.start_datetime
        appt.end_datetime = data.end_datetime
        appt.master_id = data.master_id
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            if _is_overlap_violation(exc):
                raise SlotConflict(
                    data.master_id, data.start_datetime, data.end_datetime
                ) from exc
            raise
        await self.session.refresh(appt)
        return appt

    # ---- queries ---------------------------------------------------------

    async def get(self, appt_id: int) -> Appointment | None:
        return await self.session.get(Appointment, appt_id)

    def _filtered_stmt(
        self,
        *,
        master_id: int | None,
        statuses: list[str] | None,
        date_from: datetime | None,
        date_to: datetime | None,
    ):
        conditions = []
        if master_id is not None:
            conditions.append(Appointment.master_id == master_id)
        if statuses:
            conditions.append(Appointment.status.in_(statuses))
        if date_from is not None:
            conditions.append(Appointment.start_datetime >= date_from)
        if date_to is not None:
            conditions.append(Appointment.start_datetime < date_to)

        stmt = select(Appointment).order_by(Appointment.start_datetime.desc())
        if conditions:
            stmt = stmt.where(and_(*conditions))
        return stmt

    async def list_filtered(
        self,
        *,
        master_id: int | None = None,
        statuses: list[str] | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        page: int = 1,
        per_page: int = 50,
    ) -> tuple[list[Appointment], int]:
        """Возвращает (items, total). Сохраняем кортеж для совместимости с роутером."""
        stmt = self._filtered_stmt(
            master_id=master_id, statuses=statuses,
            date_from=date_from, date_to=date_to,
        )
        p: Page = await paginate(self.session, stmt, page=page, per_page=per_page)
        return p.items, p.total

    async def list_for_day(
        self, day: date, master_id: int | None = None
    ) -> list[Appointment]:
        start = datetime.combine(day, time(0, 0), tzinfo=timezone.utc)
        end = datetime.combine(day, time(23, 59, 59), tzinfo=timezone.utc)
        stmt = self._filtered_stmt(
            master_id=master_id,
            statuses=None,
            date_from=start,
            date_to=end,
        )
        # До 500 за день — без отдельного count, просто execute.
        return list(
            (await self.session.execute(stmt.limit(500))).scalars()
        )
