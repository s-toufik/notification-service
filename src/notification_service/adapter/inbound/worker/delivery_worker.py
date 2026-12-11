from notification_service.application.port.inbound.deliver_notification_port import (
    DeliverNotificationPort,
)


class DeliveryWorker:
    def __init__(self, deliver: DeliverNotificationPort) -> None:
        self._deliver = deliver

    async def drain(self) -> int:
        delivered = 0
        while await self._deliver.handle():
            delivered += 1
        return delivered
