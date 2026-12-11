from pycraftcore.logger.port import Logger
from pycraftcore.work_queue import WorkQueue

from notification_service.application.port.outbound.clock import Clock
from notification_service.application.port.outbound.notification_repository import (
    NotificationRepository,
)
from notification_service.domain.model.notification.delivery_status import DeliveryStatus

REAP_BATCH: int = 50
INTERRUPTED: str = "The delivery was interrupted; retry it to send it again"


class ReapInterruptedDeliveries:
    def __init__(
        self,
        queue: WorkQueue,
        repository: NotificationRepository,
        clock: Clock,
        logger: Logger,
    ) -> None:
        self._queue = queue
        self._repository = repository
        self._clock = clock
        self._logger = logger

    async def handle(self) -> int:
        reaped = 0
        for notification_id in await self._queue.expired(REAP_BATCH):
            notification = await self._repository.get(notification_id)
            if notification is None or notification.status is not DeliveryStatus.SENDING:
                continue
            failed = notification.failed(INTERRUPTED, self._clock.now())
            if await self._repository.save(failed, DeliveryStatus.SENDING):
                reaped += 1
                self._logger.warning(f"Notification {notification_id}: {INTERRUPTED}")
        return reaped
