from typing import Protocol

from notification_service.domain.model.notification.notification_request import (
    NotificationRequest,
)


class ReceiveNotificationPort(Protocol):
    async def handle(self, request: NotificationRequest) -> bool: ...
