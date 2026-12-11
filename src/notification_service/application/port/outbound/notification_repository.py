from typing import Protocol

from notification_service.application.port.inbound.list_notifications_port import (
    NotificationQuery,
)
from notification_service.domain.model.notification.delivery_status import DeliveryStatus
from notification_service.domain.model.notification.notification import Notification


class NotificationRepository(Protocol):
    async def register(self, notification: Notification) -> bool: ...

    async def save(self, notification: Notification, expected: DeliveryStatus) -> bool: ...

    async def get(self, notification_id: str) -> Notification | None: ...

    async def find(self, query: NotificationQuery) -> tuple[Notification, ...]: ...
