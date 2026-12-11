from pycraftcore.logger.port import Logger

from notification_service.application.port.outbound.clock import Clock
from notification_service.application.port.outbound.notification_repository import (
    NotificationRepository,
)
from notification_service.domain.model.notification.notification import Notification
from notification_service.domain.model.notification.notification_request import (
    NotificationRequest,
)


class ReceiveNotification:
    def __init__(self, repository: NotificationRepository, clock: Clock, logger: Logger) -> None:
        self._repository = repository
        self._clock = clock
        self._logger = logger

    async def handle(self, request: NotificationRequest) -> bool:
        registered = await self._repository.register(
            Notification.requested(request, self._clock.now())
        )
        if not registered:
            self._logger.info(f"Notification {request.id} was already received")
        return registered
