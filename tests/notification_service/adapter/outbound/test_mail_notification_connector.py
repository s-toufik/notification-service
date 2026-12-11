import pytest
from pycraftcore.mail import MailDeliveryException, MailFormat, MailMessage, MailReceipt

from notification_service.adapter.outbound.connector.mail.mail_notification_connector import (
    MailNotificationConnector,
)
from notification_service.domain.exception.delivery_failure_exception import (
    DeliveryFailureException,
)
from notification_service.domain.model.notification.body_format import BodyFormat
from notification_service.domain.model.notification.notification_content import (
    NotificationContent,
)


class FakeMail:
    def __init__(self, failure: MailDeliveryException | None = None) -> None:
        self.sent: list[MailMessage] = []
        self.failure = failure

    async def send(self, message: MailMessage) -> MailReceipt:
        if self.failure:
            raise self.failure
        self.sent.append(message)
        return MailReceipt(message.recipients, "<1@example.com>")

    async def close(self) -> None:
        return None


async def test_the_content_becomes_a_mail_to_the_target() -> None:
    mail = FakeMail()

    receipt = await MailNotificationConnector(mail).deliver(
        "you@example.com", NotificationContent("Digest", "plain", BodyFormat.TEXT)
    )

    assert receipt.reference == "<1@example.com>"
    assert mail.sent == [MailMessage(("you@example.com",), "Digest", "plain", MailFormat.text)]


@pytest.mark.parametrize("permanent", [True, False])
async def test_a_mail_failure_keeps_whether_it_is_permanent(permanent: bool) -> None:
    connector = MailNotificationConnector(FakeMail(MailDeliveryException("nope", permanent)))

    with pytest.raises(DeliveryFailureException) as raised:
        await connector.deliver("you@example.com", NotificationContent("Digest", ""))

    assert (raised.value.reason, raised.value.permanent) == ("nope", permanent)


async def test_a_message_the_mail_client_refuses_fails_for_good() -> None:
    with pytest.raises(DeliveryFailureException) as raised:
        await MailNotificationConnector(FakeMail()).deliver(
            "#alerts", NotificationContent("Digest", "")
        )

    assert raised.value.permanent
