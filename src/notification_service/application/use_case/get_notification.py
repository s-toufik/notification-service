from notification_service.application.port.outbound.notification_repository import (
    NotificationRepository,
)
from notification_service.domain.exception.notification_not_found_exception import (
    NotificationNotFoundException,
)
from notification_service.domain.model.notification.notification import Notification


class GetNotification:
    def __init__(self, repository: NotificationRepository) -> None:
        self._repository = repository

    async def handle(self, notification_id: str, owner: str | None = None) -> Notification:
        notification = await self._repository.get(notification_id)
        if notification is None or (owner is not None and notification.owner != owner):
            raise NotificationNotFoundException(f"No notification {notification_id}")
        return notification
