from notification_service.application.port.inbound.list_notifications_port import (
    NotificationQuery,
)
from notification_service.application.port.outbound.notification_repository import (
    NotificationRepository,
)
from notification_service.domain.model.notification.notification import Notification


class ListNotifications:
    def __init__(self, repository: NotificationRepository) -> None:
        self._repository = repository

    async def handle(self, query: NotificationQuery) -> tuple[Notification, ...]:
        return await self._repository.find(query)
