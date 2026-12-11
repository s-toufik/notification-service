from dataclasses import replace

import pytest

from notification_service.application.service.delivery_settings import DeliverySettings
from notification_service.application.service.notification_channels import NotificationChannels
from notification_service.application.use_case.deliver_notification import DeliverNotification
from notification_service.application.use_case.get_notification import GetNotification
from notification_service.application.use_case.reap_interrupted_deliveries import (
    ReapInterruptedDeliveries,
)
from notification_service.application.use_case.receive_notification import ReceiveNotification
from notification_service.application.use_case.retry_notification import RetryNotification
from notification_service.domain.exception.delivery_failure_exception import (
    DeliveryFailureException,
)
from notification_service.domain.exception.illegal_transition_exception import (
    IllegalTransitionException,
)
from notification_service.domain.model.notification.delivery_receipt import DeliveryReceipt
from notification_service.domain.model.notification.delivery_status import DeliveryStatus
from tests.conftest import FakeLogger
from tests.support.notifications import (
    FakeClock,
    InMemoryNotificationRepository,
    InMemoryQueue,
    RecordingSleeper,
    ScriptedConnector,
    a_notification,
    a_request,
    a_route,
)

SETTINGS = DeliverySettings(worker="pod-a", attempts=3, retry_delay=2.0)


class Desk:
    def __init__(self, connector: ScriptedConnector, *notifications, logger=None) -> None:
        self.repository = InMemoryNotificationRepository(*notifications)
        self.queue = InMemoryQueue(self.repository)
        self.sleeper = RecordingSleeper()
        self.connector = connector
        self.clock = FakeClock()
        self.deliver = DeliverNotification(
            self.queue,
            self.repository,
            NotificationChannels([a_route(connector)]),
            SETTINGS,
            self.clock,
            self.sleeper,
            logger or FakeLogger(),
        )

    def stored(self, notification_id: str = "n-1"):
        return self.repository.stored[notification_id]


async def test_a_notification_is_received_once(logger) -> None:
    repository = InMemoryNotificationRepository()
    receive = ReceiveNotification(repository, FakeClock(), logger)

    first = await receive.handle(a_request())
    again = await receive.handle(a_request())

    assert (first, again) == (True, False)
    assert repository.stored["n-1"].status is DeliveryStatus.PENDING


async def test_a_pending_notification_is_sent_to_its_target() -> None:
    desk = Desk(ScriptedConnector(DeliveryReceipt("1712.0001")), a_notification())

    assert await desk.deliver.handle() is True
    assert await desk.deliver.handle() is False

    sent = desk.stored()
    assert (sent.status, sent.target, sent.reference, sent.attempts) == (
        DeliveryStatus.SENT,
        "#alerts",
        "1712.0001",
        1,
    )
    assert desk.connector.sent[0][0] == "#alerts"


async def test_no_target_goes_to_the_channel_default() -> None:
    desk = Desk(ScriptedConnector(), a_notification(target=None))

    await desk.deliver.handle()

    assert desk.connector.sent[0][0] == "#homelab"


async def test_a_transient_failure_is_retried_with_a_growing_delay() -> None:
    connector = ScriptedConnector(
        DeliveryFailureException("rate limited"),
        DeliveryFailureException("rate limited"),
        DeliveryReceipt("1712.0002"),
    )
    desk = Desk(connector, a_notification())

    await desk.deliver.handle()

    assert desk.sleeper.delays == [2.0, 4.0]
    assert (desk.stored().status, desk.stored().attempts) == (DeliveryStatus.SENT, 3)


async def test_a_permanent_failure_fails_at_once() -> None:
    desk = Desk(
        ScriptedConnector(DeliveryFailureException("channel_not_found", permanent=True)),
        a_notification(),
    )

    await desk.deliver.handle()

    assert (desk.stored().status, desk.stored().last_error) == (
        DeliveryStatus.FAILED,
        "channel_not_found",
    )
    assert desk.sleeper.delays == []


async def test_the_last_attempt_fails_the_notification() -> None:
    failure = DeliveryFailureException("Slack could not be reached")
    desk = Desk(ScriptedConnector(failure, failure, failure), a_notification())

    await desk.deliver.handle()

    assert (desk.stored().status, desk.stored().attempts) == (DeliveryStatus.FAILED, 3)


async def test_an_unknown_channel_or_a_refused_target_fails_without_sending() -> None:
    desk = Desk(
        ScriptedConnector(),
        a_notification(id="n-1", channel="discord"),
        a_notification(id="n-2", target="#random"),
    )

    await desk.deliver.handle()
    await desk.deliver.handle()

    assert desk.connector.sent == []
    assert "No discord channel" in (desk.stored("n-1").last_error or "")
    assert "may not post to #random" in (desk.stored("n-2").last_error or "")


async def test_a_lost_lease_stops_the_delivery() -> None:
    desk = Desk(ScriptedConnector(), a_notification())
    desk.queue.lost.add("n-1")

    await desk.deliver.handle()

    assert desk.connector.sent == []
    assert desk.stored().status is DeliveryStatus.SENDING


async def test_an_interrupted_delivery_is_failed_by_the_reaper(logger) -> None:
    repository = InMemoryNotificationRepository(
        a_notification(status=DeliveryStatus.SENDING), a_notification(id="n-2")
    )
    queue = InMemoryQueue(repository)
    queue.expired_ids = ("n-1", "n-2")

    reaped = await ReapInterruptedDeliveries(queue, repository, FakeClock(), logger).handle()

    assert reaped == 1
    assert repository.stored["n-1"].status is DeliveryStatus.FAILED
    assert repository.stored["n-2"].status is DeliveryStatus.PENDING


async def test_only_its_owner_retries_a_failed_notification() -> None:
    failed = replace(a_notification(), status=DeliveryStatus.FAILED, attempts=3)
    repository = InMemoryNotificationRepository(failed)
    retry = RetryNotification(GetNotification(repository), repository, FakeClock())

    retried = await retry.handle("n-1", "you")

    assert (retried.status, retried.attempts) == (DeliveryStatus.PENDING, 0)
    with pytest.raises(IllegalTransitionException):
        await retry.handle("n-1", "you")
