import pytest
from pycraftcore.chat import ChatDeliveryException, ChatMessage, ChatReceipt, MessageFormat

from notification_service.adapter.outbound.connector.chat.chat_notification_connector import (
    ChatNotificationConnector,
)
from notification_service.domain.exception.delivery_failure_exception import (
    DeliveryFailureException,
)
from notification_service.domain.model.notification.body_format import BodyFormat
from notification_service.domain.model.notification.notification_content import (
    NotificationContent,
)


class FakeChat:
    def __init__(self, failure: ChatDeliveryException | None = None) -> None:
        self.posted: list[ChatMessage] = []
        self.failure = failure
        self.closed = False

    async def post(self, message: ChatMessage) -> ChatReceipt:
        if self.failure:
            raise self.failure
        self.posted.append(message)
        return ChatReceipt(message.target, "1712.0001")

    async def close(self) -> None:
        self.closed = True


async def test_the_content_becomes_a_chat_message() -> None:
    chat = FakeChat()

    receipt = await ChatNotificationConnector(chat).deliver(
        "#alerts", NotificationContent("Digest", "plain", BodyFormat.TEXT)
    )

    assert receipt.reference == "1712.0001"
    assert chat.posted == [ChatMessage("#alerts", "Digest", "plain", MessageFormat.text)]


@pytest.mark.parametrize("permanent", [True, False])
async def test_a_chat_failure_keeps_whether_it_is_permanent(permanent: bool) -> None:
    connector = ChatNotificationConnector(FakeChat(ChatDeliveryException("nope", permanent)))

    with pytest.raises(DeliveryFailureException) as raised:
        await connector.deliver("#alerts", NotificationContent("Digest", ""))

    assert (raised.value.reason, raised.value.permanent) == ("nope", permanent)


async def test_closing_closes_the_client() -> None:
    chat = FakeChat()

    await ChatNotificationConnector(chat).close()

    assert chat.closed
