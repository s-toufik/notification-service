from pycraftcore.chat import ChatClient, ChatDeliveryException, ChatMessage

from notification_service.adapter.constant.message_formats import CHAT_FORMATS
from notification_service.domain.exception.delivery_failure_exception import (
    DeliveryFailureException,
)
from notification_service.domain.model.notification.delivery_receipt import DeliveryReceipt
from notification_service.domain.model.notification.notification_content import (
    NotificationContent,
)


class ChatNotificationConnector:
    def __init__(self, client: ChatClient) -> None:
        self._client = client

    async def deliver(self, target: str, content: NotificationContent) -> DeliveryReceipt:
        message = ChatMessage(target, content.subject, content.body, CHAT_FORMATS[content.format])
        try:
            receipt = await self._client.post(message)
        except ChatDeliveryException as failure:
            raise DeliveryFailureException(failure.reason, permanent=failure.permanent) from failure
        return DeliveryReceipt(receipt.message_id)

    async def close(self) -> None:
        await self._client.close()
