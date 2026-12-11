import asyncio
from collections.abc import Awaitable, Callable
from datetime import timedelta

from pycraftcore.logger.port import Logger
from pycraftcore.messaging import EventConsumer, ReceivedEvent

from notification_service.adapter.constant.notification_events import NOTIFICATION_REQUESTED
from notification_service.adapter.inbound.kafka.notification_request_reader import (
    NotificationRequestReader,
)
from notification_service.application.port.inbound.receive_notification_port import (
    ReceiveNotificationPort,
)

RESTART_DELAY: timedelta = timedelta(seconds=5)
MAX_RESTART_DELAY: timedelta = timedelta(minutes=1)

Sleep = Callable[[float], Awaitable[None]]


class NotificationRequestListener:
    def __init__(
        self,
        consumer: EventConsumer,
        reader: NotificationRequestReader,
        receive: ReceiveNotificationPort,
        logger: Logger,
        sleep: Sleep = asyncio.sleep,
    ) -> None:
        self._consumer = consumer
        self._reader = reader
        self._receive = receive
        self._logger = logger
        self._sleep = sleep

    async def __call__(self, received: ReceivedEvent) -> None:
        if received.event.type != NOTIFICATION_REQUESTED:
            self._logger.debug(f"Ignored {received.event.type} {received.event.id}")
            return
        await self._receive.handle(self._reader.read(received.event))

    async def run(self) -> None:
        delay: timedelta = RESTART_DELAY
        while True:
            try:
                await self._consumer.run(self)
                return
            except Exception as error:
                self._logger.error(f"Notification requests stopped: {error!r}; again in {delay}")
            await self._sleep(delay.total_seconds())
            delay = min(delay * 2, MAX_RESTART_DELAY)
