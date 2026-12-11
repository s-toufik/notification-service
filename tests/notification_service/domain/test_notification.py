import pytest

from notification_service.domain.exception.illegal_transition_exception import (
    IllegalTransitionException,
)
from notification_service.domain.exception.invalid_notification_exception import (
    InvalidNotificationException,
)
from notification_service.domain.model.notification.delivery_receipt import DeliveryReceipt
from notification_service.domain.model.notification.delivery_status import DeliveryStatus
from notification_service.domain.model.notification.notification_content import (
    NotificationContent,
)
from tests.support.notifications import START, a_notification, a_request


def test_a_request_is_trimmed_and_its_correlation_frozen() -> None:
    request = a_request(target="  ", channel=" slack ", correlation={"run_id": 7})

    assert request.target is None
    assert request.channel == "slack"
    assert dict(request.correlation) == {"run_id": "7"}


def test_a_request_needs_a_subject() -> None:
    with pytest.raises(InvalidNotificationException, match="subject"):
        NotificationContent("  ", "body")


def test_a_delivery_moves_from_pending_to_sent() -> None:
    sending = a_notification().sending("#alerts", START)
    sent = sending.sent(DeliveryReceipt("1712.0001"), START)

    assert (sending.status, sending.attempts, sending.target) == (
        DeliveryStatus.SENDING,
        1,
        "#alerts",
    )
    assert (sent.status, sent.reference, sent.sent_at) == (DeliveryStatus.SENT, "1712.0001", START)


def test_a_retry_keeps_sending_with_the_last_error() -> None:
    retrying = a_notification().sending("#alerts", START).retrying("rate limited", START)

    assert (retrying.status, retrying.last_error) == (DeliveryStatus.SENDING, "rate limited")


def test_only_a_failed_notification_is_resubmitted() -> None:
    failed = a_notification().sending("#alerts", START).failed("refused", START)

    resubmitted = failed.resubmitted(START)

    assert (resubmitted.status, resubmitted.attempts, resubmitted.last_error) == (
        DeliveryStatus.PENDING,
        0,
        None,
    )
    with pytest.raises(IllegalTransitionException):
        a_notification().resubmitted(START)
