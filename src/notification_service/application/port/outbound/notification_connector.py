from typing import Protocol

from notification_service.domain.model.notification.delivery_receipt import DeliveryReceipt
from notification_service.domain.model.notification.notification_content import (
    NotificationContent,
)


class NotificationConnector(Protocol):
    async def deliver(self, target: str, content: NotificationContent) -> DeliveryReceipt: ...

    async def close(self) -> None: ...
