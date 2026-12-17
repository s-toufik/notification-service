import asyncio
from collections.abc import Awaitable, Callable
from contextlib import suppress
from datetime import timedelta
from functools import cached_property

from pycraftcore.application_configuration import ApplicationConfiguration
from pycraftcore.application_configuration.model import AsgiServer
from pycraftcore.jwt import TokenVerifier
from pycraftcore.logger.port import Logger
from pycraftcore.scheduling import PeriodicJob
from pycraftcore.web.actuator import Actuator

from bootstrap.application.application_metadata import (
    APPLICATION_AUTHORS,
    APPLICATION_NAME,
    APPLICATION_VERSION,
)
from bootstrap.configuration.server_parameters import ServerParameters
from bootstrap.di.notification_di import NotificationDI
from notification_service.adapter.inbound.kafka.notification_request_listener import (
    NotificationRequestListener,
)
from notification_service.adapter.inbound.kafka.notification_request_reader import (
    NotificationRequestReader,
)
from notification_service.adapter.inbound.worker.delivery_worker import DeliveryWorker
from notification_service.application.port.inbound.deliver_notification_port import (
    DeliverNotificationPort,
)
from notification_service.application.port.inbound.get_notification_port import (
    GetNotificationPort,
)
from notification_service.application.port.inbound.list_notifications_port import (
    ListNotificationsPort,
)
from notification_service.application.port.inbound.reap_interrupted_deliveries_port import (
    ReapInterruptedDeliveriesPort,
)
from notification_service.application.port.inbound.receive_notification_port import (
    ReceiveNotificationPort,
)
from notification_service.application.port.inbound.retry_notification_port import (
    RetryNotificationPort,
)
from notification_service.application.use_case.deliver_notification import DeliverNotification
from notification_service.application.use_case.get_notification import GetNotification
from notification_service.application.use_case.list_notifications import ListNotifications
from notification_service.application.use_case.reap_interrupted_deliveries import (
    ReapInterruptedDeliveries,
)
from notification_service.application.use_case.receive_notification import ReceiveNotification
from notification_service.application.use_case.retry_notification import RetryNotification

WORKER_POLL: timedelta = timedelta(seconds=1)
REAPER_INTERVAL: timedelta = timedelta(seconds=30)


class NotificationContainer(NotificationDI):
    _ready: bool = False

    @property
    def logging(self) -> Logger:
        return self._logging

    @property
    def application_configuration(self) -> ApplicationConfiguration:
        return self._configuration

    @property
    def server(self) -> AsgiServer:
        return self._server

    @property
    def server_parameters(self) -> ServerParameters:
        return self._server_parameters

    @property
    def token_verifier(self) -> TokenVerifier:
        return self._token_verifier

    @cached_property
    def receive_notification(self) -> ReceiveNotificationPort:
        return ReceiveNotification(self._notifications, self._clock, self._logging)

    @cached_property
    def deliver_notification(self) -> DeliverNotificationPort:
        return DeliverNotification(
            self._queue,
            self._notifications,
            self._channels,
            self._server_parameters.delivery,
            self._clock,
            self._sleeper,
            self._logging,
        )

    @cached_property
    def reap_interrupted_deliveries(self) -> ReapInterruptedDeliveriesPort:
        return ReapInterruptedDeliveries(
            self._queue, self._notifications, self._clock, self._logging
        )

    @cached_property
    def get_notification(self) -> GetNotificationPort:
        return GetNotification(self._notifications)

    @cached_property
    def list_notifications(self) -> ListNotificationsPort:
        return ListNotifications(self._notifications)

    @cached_property
    def retry_notification(self) -> RetryNotificationPort:
        return RetryNotification(self.get_notification, self._notifications, self._clock)

    @cached_property
    def actuator(self) -> Actuator:
        return Actuator(
            name=APPLICATION_NAME,
            version=APPLICATION_VERSION,
            environment=self._settings.deployment_environment,
            authors=APPLICATION_AUTHORS,
            is_ready=lambda: self.is_ready,
        )

    @cached_property
    def _jobs(self) -> list[PeriodicJob]:
        return []

    @cached_property
    def _background(self) -> list[asyncio.Task[None]]:
        return []

    async def boot(self) -> None:
        _ = self._telemetry_provider
        self._repository = await self._storage.repository()
        _ = self._channels
        if not self._background:
            listener = NotificationRequestListener(
                self._messaging.consumer,
                NotificationRequestReader(),
                self.receive_notification,
                self._logging,
            )
            self._background.append(
                asyncio.create_task(listener.run(), name="notification-requests")
            )
            worker = DeliveryWorker(self.deliver_notification)
            for slot in range(self._server_parameters.workers):
                self._job(f"delivery-worker-{slot}", WORKER_POLL, worker.drain)
            self._job("delivery-reaper", REAPER_INTERVAL, self.reap_interrupted_deliveries.handle)
        self._ready = True
        self.logging.info(
            f"Notification container booted with channels {', '.join(self._channels.names)}"
        )

    async def stop(self) -> None:
        self._ready = False
        for job in self._jobs:
            await job.stop()
        while self._background:
            task = self._background.pop()
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        await self.close()
        self.logging.info("Notification container shut down")

    @property
    def is_ready(self) -> bool:
        return self._ready

    def _job(self, name: str, interval: timedelta, work: Callable[[], Awaitable[object]]) -> None:
        job = PeriodicJob(name, interval, work, self._logging)
        self._jobs.append(job)
        self._background.append(asyncio.create_task(job.run(), name=name))
