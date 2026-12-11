from collections.abc import Iterable
from dataclasses import dataclass

from notification_service.application.port.outbound.notification_connector import (
    NotificationConnector,
)
from notification_service.domain.exception.channel_unavailable_exception import (
    ChannelUnavailableException,
)
from notification_service.domain.model.channel.channel import Channel


@dataclass(frozen=True, slots=True)
class ChannelRoute:
    channel: Channel
    connector: NotificationConnector


class NotificationChannels:
    def __init__(self, routes: Iterable[ChannelRoute]) -> None:
        self._routes: dict[str, ChannelRoute] = {}
        for route in routes:
            if route.channel.name in self._routes:
                raise ValueError(f"Channel {route.channel.name} is configured twice")
            self._routes[route.channel.name] = route

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(self._routes)

    def route(self, name: str) -> ChannelRoute:
        try:
            return self._routes[name]
        except KeyError:
            raise ChannelUnavailableException(f"No {name} channel is configured") from None

    async def close(self) -> None:
        for route in self._routes.values():
            await route.connector.close()
