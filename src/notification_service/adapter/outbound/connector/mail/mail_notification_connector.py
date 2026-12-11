from pycraftcore.mail import MailClient, MailDeliveryException, MailMessage

from notification_service.adapter.constant.message_formats import MAIL_FORMATS
from notification_service.domain.exception.delivery_failure_exception import (
    DeliveryFailureException,
)
from notification_service.domain.model.notification.delivery_receipt import DeliveryReceipt
from notification_service.domain.model.notification.notification_content import (
    NotificationContent,
)


class MailNotificationConnector:
    def __init__(self, client: MailClient) -> None:
        self._client = client

    async def deliver(self, target: str, content: NotificationContent) -> DeliveryReceipt:
        try:
            message = MailMessage(
                (target,), content.subject, content.body, MAIL_FORMATS[content.format]
            )
        except ValueError as refusal:
            raise DeliveryFailureException(str(refusal), permanent=True) from refusal
        try:
            receipt = await self._client.send(message)
        except MailDeliveryException as failure:
            raise DeliveryFailureException(failure.reason, permanent=failure.permanent) from failure
        return DeliveryReceipt(receipt.message_id)

    async def close(self) -> None:
        await self._client.close()
