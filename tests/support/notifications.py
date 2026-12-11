from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Any

from notification_service.application.port.inbound.list_notifications_port import (
    NotificationQuery,
)
from notification_service.application.service.notification_channels import ChannelRoute
from notification_service.domain.exception.delivery_failure_exception import (
    DeliveryFailureException,
)
from notification_service.domain.model.channel.slack_channel import SlackChannel
from notification_service.domain.model.notification.delivery_receipt import DeliveryReceipt
from notification_service.domain.model.notification.delivery_status import DeliveryStatus
from notification_service.domain.model.notification.notification import Notification
from notification_service.domain.model.notification.notification_content import (
    NotificationContent,
)
from notification_service.domain.model.notification.notification_request import (
    NotificationRequest,
)

START = datetime(2026, 12, 10, 9, 0, tzinfo=UTC)
SLACK = SlackChannel(
    name="slack", default_target="#homelab", allowed_targets=frozenset({"#homelab", "#alerts"})
)


def a_request(**overrides: Any) -> NotificationRequest:
    values: dict[str, Any] = {
        "id": "n-1",
        "channel": "slack",
        "target": "#alerts",
        "content": NotificationContent("Homelab report", "*All good*\n- 3 nodes"),
        "owner": "you",
        "source": "tasker-service",
        "correlation": {"run_id": "r-1"},
    }
    values.update(overrides)
    return NotificationRequest(**values)


def a_notification(**overrides: Any) -> Notification:
    return replace(Notification.requested(a_request(), START), **overrides)


class FakeClock:
    def __init__(self, start: datetime = START) -> None:
        self.moment = start

    def now(self) -> datetime:
        self.moment += timedelta(seconds=1)
        return self.moment


class RecordingSleeper:
    def __init__(self) -> None:
        self.delays: list[float] = []

    async def sleep(self, seconds: float) -> None:
        self.delays.append(seconds)


class InMemoryNotificationRepository:
    def __init__(self, *notifications: Notification) -> None:
        self.stored: dict[str, Notification] = {n.id: n for n in notifications}
        self.history: list[Notification] = []

    async def register(self, notification: Notification) -> bool:
        if notification.id in self.stored:
            return False
        self.stored[notification.id] = notification
        return True

    async def save(self, notification: Notification, expected: DeliveryStatus) -> bool:
        current = self.stored.get(notification.id)
        if current is None or current.status is not expected:
            return False
        self.stored[notification.id] = notification
        self.history.append(notification)
        return True

    async def get(self, notification_id: str) -> Notification | None:
        return self.stored.get(notification_id)

    async def find(self, query: NotificationQuery) -> tuple[Notification, ...]:
        found = [
            n
            for n in self.stored.values()
            if (query.owner is None or n.owner == query.owner)
            and (query.status is None or n.status is query.status)
        ]
        return tuple(sorted(found, key=lambda n: n.requested_at, reverse=True)[: query.limit])


class InMemoryQueue:
    def __init__(self, repository: InMemoryNotificationRepository) -> None:
        self._repository = repository
        self.leases: dict[str, str] = {}
        self.lost: set[str] = set()
        self.expired_ids: tuple[str, ...] = ()

    async def claim(self, worker: str) -> str | None:
        for notification in sorted(self._repository.stored.values(), key=lambda n: n.requested_at):
            if notification.status is DeliveryStatus.PENDING:
                self._repository.stored[notification.id] = replace(
                    notification, status=DeliveryStatus.SENDING
                )
                self.leases[notification.id] = worker
                return notification.id
        return None

    async def renew(self, worker: str, item_id: str) -> bool:
        return item_id not in self.lost and self.leases.get(item_id) == worker

    async def expired(self, limit: int) -> tuple[str, ...]:
        return self.expired_ids[:limit]


class ScriptedConnector:
    def __init__(self, *outcomes: DeliveryReceipt | DeliveryFailureException) -> None:
        self._outcomes = list(outcomes)
        self.sent: list[tuple[str, NotificationContent]] = []
        self.closed = False

    async def deliver(self, target: str, content: NotificationContent) -> DeliveryReceipt:
        self.sent.append((target, content))
        outcome = self._outcomes.pop(0) if self._outcomes else DeliveryReceipt("ts-1")
        if isinstance(outcome, DeliveryFailureException):
            raise outcome
        return outcome

    async def close(self) -> None:
        self.closed = True


def a_route(connector: ScriptedConnector) -> ChannelRoute:
    return ChannelRoute(SLACK, connector)
