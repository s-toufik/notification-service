import re
from typing import Any

from pycraftcore.repository.port import AsyncRepository

from notification_service.adapter.constant.notification_events import TABLE_NAME_PATTERN
from notification_service.adapter.outbound.postgres.notification_row_mapper import (
    NOTIFICATION_COLUMNS,
    NOTIFICATION_PLACEHOLDERS,
    NotificationRowMapper,
)
from notification_service.application.port.inbound.list_notifications_port import (
    NotificationQuery,
)
from notification_service.domain.model.notification.delivery_status import DeliveryStatus
from notification_service.domain.model.notification.notification import Notification


class PostgresNotificationRepository:
    def __init__(
        self, repository: AsyncRepository, table: str, mapper: NotificationRowMapper
    ) -> None:
        if not re.fullmatch(TABLE_NAME_PATTERN, table):
            raise ValueError(f"Not a table name: {table!r}")
        self._repository = repository
        self._table = table
        self._mapper = mapper

    async def register(self, notification: Notification) -> bool:
        rows = await self._repository.execute(
            f"INSERT INTO {self._table} ({NOTIFICATION_COLUMNS}) "
            f"VALUES ({NOTIFICATION_PLACEHOLDERS}) ON CONFLICT (id) DO NOTHING RETURNING id",
            self._mapper.parameters(notification),
        )
        return bool(rows)

    async def save(self, notification: Notification, expected: DeliveryStatus) -> bool:
        rows = await self._repository.execute(
            f"UPDATE {self._table} SET status = %s, target = %s, attempts = %s, "
            "last_error = %s, reference = %s, updated_at = %s, sent_at = %s "
            "WHERE id = %s AND status = %s RETURNING id",
            self._mapper.change_parameters(notification, expected),
        )
        return bool(rows)

    async def get(self, notification_id: str) -> Notification | None:
        rows = await self._repository.execute(
            f"SELECT {NOTIFICATION_COLUMNS} FROM {self._table} WHERE id = %s",
            (notification_id,),
        )
        return self._mapper.notification(rows[0]) if rows else None

    async def find(self, query: NotificationQuery) -> tuple[Notification, ...]:
        conditions: list[str] = []
        parameters: list[Any] = []
        if query.owner is not None:
            conditions.append("owner = %s")
            parameters.append(query.owner)
        if query.status is not None:
            conditions.append("status = %s")
            parameters.append(query.status.value)
        if query.before is not None:
            conditions.append("requested_at < %s")
            parameters.append(query.before)
        where: str = f"WHERE {' AND '.join(conditions)} " if conditions else ""
        rows = await self._repository.execute(
            f"SELECT {NOTIFICATION_COLUMNS} FROM {self._table} {where}"
            "ORDER BY requested_at DESC, id LIMIT %s",
            (*parameters, query.limit),
        )
        return tuple(self._mapper.notification(row) for row in rows)
