from datetime import datetime

from pycraftcore.logger.port import Logger
from pycraftcore.work_queue import WorkQueue

from notification_service.application.port.outbound.clock import Clock
from notification_service.application.port.outbound.notification_repository import (
    NotificationRepository,
)
from notification_service.application.port.outbound.sleeper import Sleeper
from notification_service.application.service.delivery_settings import DeliverySettings
from notification_service.application.service.notification_channels import (
    ChannelRoute,
    NotificationChannels,
)
from notification_service.domain.exception.channel_unavailable_exception import (
    ChannelUnavailableException,
)
from notification_service.domain.exception.delivery_failure_exception import (
    DeliveryFailureException,
)
from notification_service.domain.exception.target_not_allowed_exception import (
    TargetNotAllowedException,
)
from notification_service.domain.model.notification.delivery_status import DeliveryStatus
from notification_service.domain.model.notification.notification import Notification

LEASE_LOST: str = "The delivery lost its lease to another worker"


class DeliverNotification:
    def __init__(
        self,
        queue: WorkQueue,
        repository: NotificationRepository,
        channels: NotificationChannels,
        settings: DeliverySettings,
        clock: Clock,
        sleeper: Sleeper,
        logger: Logger,
    ) -> None:
        self._queue = queue
        self._repository = repository
        self._channels = channels
        self._settings = settings
        self._clock = clock
        self._sleeper = sleeper
        self._logger = logger

    async def handle(self) -> bool:
        notification_id = await self._queue.claim(self._settings.worker)
        if notification_id is None:
            return False
        notification = await self._repository.get(notification_id)
        if notification is None:
            return True
        try:
            route = self._channels.route(notification.channel)
            target = route.channel.target_for(notification.target)
        except (ChannelUnavailableException, TargetNotAllowedException) as refusal:
            await self._moved(notification, notification.failed(str(refusal), self._now()))
            return True
        await self._deliver(notification, route, target)
        return True

    async def _deliver(self, notification: Notification, route: ChannelRoute, target: str) -> None:
        for attempt in range(1, self._settings.attempts + 1):
            if not await self._queue.renew(self._settings.worker, notification.id):
                self._logger.warning(f"Notification {notification.id}: {LEASE_LOST}")
                return
            sending = await self._moved(notification, notification.sending(target, self._now()))
            if sending is None:
                return
            notification = sending
            try:
                receipt = await route.connector.deliver(target, notification.content)
            except DeliveryFailureException as failure:
                if failure.permanent or attempt == self._settings.attempts:
                    await self._moved(
                        notification, notification.failed(failure.reason, self._now())
                    )
                    return
                retrying = await self._moved(
                    notification, notification.retrying(failure.reason, self._now())
                )
                if retrying is None:
                    return
                notification = retrying
                await self._sleeper.sleep(self._settings.delay_after(attempt))
                continue
            if await self._moved(notification, notification.sent(receipt, self._now())):
                self._logger.info(f"Notification {notification.id} sent to {target}")
            return

    async def _moved(self, current: Notification, following: Notification) -> Notification | None:
        if not await self._repository.save(following, current.status):
            self._logger.warning(f"Notification {current.id} changed while it was delivered")
            return None
        if following.status is DeliveryStatus.FAILED:
            self._logger.warning(f"Notification {following.id} failed: {following.last_error}")
        return following

    def _now(self) -> datetime:
        return self._clock.now()
