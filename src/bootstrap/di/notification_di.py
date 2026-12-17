from functools import cached_property

import httpx
from pycraftcore.oidc import JwksTokenVerifier
from pycraftcore.repository.adapter import PostgresRepository
from pycraftcore.work_queue import WorkQueueSettings
from pycraftcore.work_queue.adapter import PostgresWorkQueue

from bootstrap.configuration.server_parameters import ServerParameters
from bootstrap.constant import IDENTITY_TIMEOUT
from bootstrap.di.base_di import BaseDI
from bootstrap.di.channel_factory import ChannelFactory
from bootstrap.di.messaging_di import MessagingDI
from bootstrap.di.storage_di import StorageDI
from notification_service.adapter.outbound.clock.asyncio_sleeper import AsyncioSleeper
from notification_service.adapter.outbound.clock.system_clock import SystemClock
from notification_service.adapter.outbound.postgres.notification_row_mapper import (
    NotificationRowMapper,
)
from notification_service.adapter.outbound.postgres.postgres_notification_repository import (
    PostgresNotificationRepository,
)
from notification_service.application.service.notification_channels import (
    NotificationChannels,
)
from notification_service.domain.model.notification.delivery_status import DeliveryStatus

NOT_BOOTED: str = "The notification container is not booted"


class NotificationDI(BaseDI):
    _repository: PostgresRepository | None = None

    @cached_property
    def _server_parameters(self) -> ServerParameters:
        return ServerParameters.of(self._server)

    @cached_property
    def _identity_http(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=IDENTITY_TIMEOUT)

    @cached_property
    def _token_verifier(self) -> JwksTokenVerifier:
        return JwksTokenVerifier.of(self._server_parameters.resource_server, self._identity_http)

    @cached_property
    def _storage(self) -> StorageDI:
        return StorageDI(self._configuration, self._logging, self._register_repository)

    @cached_property
    def _messaging(self) -> MessagingDI:
        return MessagingDI(self._configuration, self._logging)

    @cached_property
    def _clock(self) -> SystemClock:
        return SystemClock()

    @cached_property
    def _sleeper(self) -> AsyncioSleeper:
        return AsyncioSleeper()

    @cached_property
    def _channels(self) -> NotificationChannels:
        factory = ChannelFactory(self._configuration)
        return NotificationChannels(
            factory.route(channel) for channel in self._server_parameters.channels
        )

    @property
    def _connected(self) -> PostgresRepository:
        if self._repository is None:
            raise RuntimeError(NOT_BOOTED)
        return self._repository

    @cached_property
    def _notifications(self) -> PostgresNotificationRepository:
        return PostgresNotificationRepository(
            self._connected, self._storage.notifications, NotificationRowMapper()
        )

    @cached_property
    def _queue(self) -> PostgresWorkQueue:
        return PostgresWorkQueue(
            self._connected,
            WorkQueueSettings(
                self._storage.notifications,
                self._server_parameters.lease,
                DeliveryStatus.PENDING.value,
                DeliveryStatus.SENDING.value,
            ),
        )

    async def close(self) -> None:
        channels = self.__dict__.get("_channels")
        if channels is not None:
            await channels.close()
        identity = self.__dict__.get("_identity_http")
        if identity is not None:
            await identity.aclose()
        await self._stop_factories()
        await self._shutdown_telemetry()
