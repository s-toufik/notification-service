from typing import Protocol


class ReapInterruptedDeliveriesPort(Protocol):
    async def handle(self) -> int: ...
