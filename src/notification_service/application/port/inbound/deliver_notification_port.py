from typing import Protocol


class DeliverNotificationPort(Protocol):
    async def handle(self) -> bool: ...
