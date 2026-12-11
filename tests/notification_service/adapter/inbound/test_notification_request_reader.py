from datetime import UTC, datetime
from typing import Any

import pytest
from pycraftcore.messaging import Event, MalformedEventException

from notification_service.adapter.inbound.kafka.notification_request_reader import (
    NotificationRequestReader,
)
from notification_service.domain.model.notification.body_format import BodyFormat

DATA: dict[str, Any] = {
    "channel": "slack",
    "to": "#alerts",
    "subject": "Digest",
    "body": "2 new items",
    "format": "text",
    "owner": "you",
    "correlation": {"run_id": "run-1", "card_path": "n"},
}


def event(subject: str | None = "n-1", **data: Any) -> Event:
    return Event(
        id="e-1",
        type="notification.requested",
        source="tasker-service",
        time=datetime(2026, 12, 10, tzinfo=UTC),
        subject=subject,
        data={**DATA, **data},
    )


def test_an_event_becomes_a_request_keyed_by_its_subject() -> None:
    request = NotificationRequestReader().read(event())

    assert (request.id, request.channel, request.target, request.source) == (
        "n-1",
        "slack",
        "#alerts",
        "tasker-service",
    )
    assert request.content.format is BodyFormat.TEXT
    assert dict(request.correlation) == {"run_id": "run-1", "card_path": "n"}


def test_no_target_and_no_body_are_allowed() -> None:
    request = NotificationRequestReader().read(event(to=None, body=None))

    assert (request.target, request.content.body) == (None, "")


@pytest.mark.parametrize(
    "broken",
    [
        {"subject": None},
        {"channel": 3},
        {"to": ["#a"]},
        {"format": "html"},
        {"correlation": "run-1"},
    ],
)
def test_an_unreadable_event_is_malformed(broken: dict[str, Any]) -> None:
    with pytest.raises(MalformedEventException):
        NotificationRequestReader().read(event(**broken))


def test_an_event_without_a_subject_is_malformed() -> None:
    with pytest.raises(MalformedEventException, match="subject"):
        NotificationRequestReader().read(event(subject=None))
