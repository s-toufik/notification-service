from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from notification_service.domain.model.notification.delivery_status import DeliveryStatus
from notification_service.domain.model.notification.notification import Notification

MAX_PAGE_SIZE: int = 200
DEFAULT_PAGE_SIZE: int = 50


@dataclass(frozen=True, slots=True)
class NotificationQuery:
    owner: str | None = None
    status: DeliveryStatus | None = None
    before: datetime | None = None
    limit: int = DEFAULT_PAGE_SIZE

    def __post_init__(self) -> None:
        if not 1 <= self.limit <= MAX_PAGE_SIZE:
            raise ValueError(f"limit must be between 1 and {MAX_PAGE_SIZE}")


class ListNotificationsPort(Protocol):
    async def handle(self, query: NotificationQuery) -> tuple[Notification, ...]: ...
