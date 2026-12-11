from notification_service.application.port.inbound.get_notification_port import (
    GetNotificationPort,
)
from notification_service.application.port.outbound.clock import Clock
from notification_service.application.port.outbound.notification_repository import (
    NotificationRepository,
)
from notification_service.domain.exception.illegal_transition_exception import (
    IllegalTransitionException,
)
from notification_service.domain.model.notification.notification import Notification


class RetryNotification:
    def __init__(
        self,
        get_notification: GetNotificationPort,
        repository: NotificationRepository,
        clock: Clock,
    ) -> None:
        self._get_notification = get_notification
        self._repository = repository
        self._clock = clock

    async def handle(self, notification_id: str, owner: str) -> Notification:
        notification = await self._get_notification.handle(notification_id, owner)
        resubmitted = notification.resubmitted(self._clock.now())
        if not await self._repository.save(resubmitted, notification.status):
            raise IllegalTransitionException(f"Notification {notification_id} changed meanwhile")
        return resubmitted
