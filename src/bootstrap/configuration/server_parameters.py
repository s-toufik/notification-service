from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from pycraftcore.application_configuration.model import AsgiServer
from pycraftcore.oidc import ResourceServerSettings

from bootstrap.configuration.channel_parameters import ChannelParameters
from notification_service.application.service.delivery_settings import DeliverySettings


@dataclass(frozen=True, slots=True)
class ServerParameters:
    resource_server: ResourceServerSettings
    delivery: DeliverySettings
    workers: int
    lease: timedelta
    channels: tuple[ChannelParameters, ...]

    def __post_init__(self) -> None:
        if self.workers < 1:
            raise ValueError("delivery_workers must be 1 or more")
        if self.lease <= timedelta(0):
            raise ValueError("delivery_lease_seconds must be greater than 0")
        if not self.channels:
            raise ValueError("At least one channel is configured")

    @classmethod
    def of(cls, server: AsgiServer) -> ServerParameters:
        parameters = server.parameters
        channels: Mapping[str, Any] = parameters["channels"] or {}
        return cls(
            resource_server=ResourceServerSettings.of(parameters["resource_server"]),
            delivery=DeliverySettings(
                worker=str(parameters["worker"]).strip(),
                attempts=int(parameters["delivery_attempts"]),
                retry_delay=float(parameters["delivery_retry_delay"]),
            ),
            workers=int(parameters["delivery_workers"]),
            lease=timedelta(seconds=int(parameters["delivery_lease_seconds"])),
            channels=tuple(ChannelParameters.of(name, raw or {}) for name, raw in channels.items()),
        )
