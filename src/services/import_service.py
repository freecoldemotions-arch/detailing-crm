"""Импорт прошлой истории работ.

Прошлые записи = `status='completed'`, `time_is_approximate=true`.
EXCLUDE constraint их не блокирует — он работает только для активных
статусов (`scheduled`, `in_progress`).
"""

import csv
from datetime import datetime, time, timezone
from decimal import Decimal, InvalidOperation
from io import StringIO

from sqlalchemy.ext.asyncio import AsyncSession

from src.models.appointment import Appointment


class ImportRowError(Exception):
    """Ошибка одной строки. Содержит индекс и поле для подсветки в UI."""

    def __init__(self, index: int, field: str, message: str):
        self.index = index
        self.field = field
        self.message = message
        super().__init__(f"row {index} [{field}]: {message}")


class ImportService:
    REQUIRED_FIELDS = (
        "client_id",
        "car_id",
        "service_id",
        "master_id",
        "service_date",
        "actual_price",
    )

    def __init__(self, session: AsyncSession):
        self.session = session

    @staticmethod
    def parse_csv(content: str) -> list[dict]:
        """CSV → list[dict]. Заголовки совпадают с REQUIRED_FIELDS + опционально `notes`."""
        reader = csv.DictReader(StringIO(content))
        return [dict(r) for r in reader]

    @staticmethod
    def _row_to_appt(row: dict, idx: int, created_by: int) -> Appointment:
        for f in ImportService.REQUIRED_FIELDS:
            if row.get(f) in (None, ""):
                raise ImportRowError(idx, f, "обязательное поле пусто")
        try:
            client_id = int(row["client_id"])
            car_id = int(row["car_id"])
            service_id = int(row["service_id"])
            master_id = int(row["master_id"])
        except (ValueError, KeyError) as exc:
            raise ImportRowError(idx, "ids", "ID должны быть числами") from exc
        try:
            service_date = datetime.fromisoformat(row["service_date"]).date()
        except ValueError as exc:
            raise ImportRowError(
                idx, "service_date", "ожидается YYYY-MM-DD"
            ) from exc
        try:
            price = Decimal(row["actual_price"])
        except InvalidOperation as exc:
            raise ImportRowError(
                idx, "actual_price", f"невалидная цена: {row['actual_price']!r}"
            ) from exc
        if price < 0:
            raise ImportRowError(idx, "actual_price", "цена не может быть отрицательной")

        # Симулируем час работы — точное время для исторических записей не важно.
        start = datetime.combine(service_date, time(12, 0), tzinfo=timezone.utc)
        end = datetime.combine(service_date, time(13, 0), tzinfo=timezone.utc)

        return Appointment(
            client_id=client_id,
            car_id=car_id,
            service_id=service_id,
            master_id=master_id,
            start_datetime=start,
            end_datetime=end,
            status="completed",
            actual_price=price,
            completed_at=end,
            time_is_approximate=True,
            notes=row.get("notes") or None,
            created_by=created_by,
        )

    async def bulk_create_completed(
        self, rows: list[dict], created_by: int
    ) -> tuple[int, list[ImportRowError]]:
        """Возвращает (число вставленных, список ошибок).

        Невалидные строки пропускаются и собираются в errors. Все валидные
        вставляются одним коммитом — частичный импорт не делаем (всё или ничего
        для строк, прошедших валидацию).
        """
        objs: list[Appointment] = []
        errors: list[ImportRowError] = []
        for idx, r in enumerate(rows, start=1):
            try:
                objs.append(self._row_to_appt(r, idx, created_by))
            except ImportRowError as exc:
                errors.append(exc)

        if objs:
            self.session.add_all(objs)
            await self.session.commit()

        return len(objs), errors
