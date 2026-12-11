from typing import Protocol

from notification_service.domain.model.notification.notification import Notification


class RetryNotificationPort(Protocol):
    async def handle(self, notification_id: str, owner: str) -> Notification: ...
