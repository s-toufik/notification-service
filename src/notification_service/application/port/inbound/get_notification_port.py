from typing import Protocol

from notification_service.domain.model.notification.notification import Notification


class GetNotificationPort(Protocol):
    async def handle(self, notification_id: str, owner: str | None = None) -> Notification: ...
