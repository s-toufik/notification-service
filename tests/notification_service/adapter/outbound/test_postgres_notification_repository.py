import json
from typing import Any

from notification_service.adapter.outbound.postgres.notification_row_mapper import (
    NOTIFICATION_COLUMNS,
    NotificationRowMapper,
)
from notification_service.adapter.outbound.postgres.postgres_notification_repository import (
    PostgresNotificationRepository,
)
from notification_service.application.port.inbound.list_notifications_port import (
    NotificationQuery,
)
from notification_service.domain.model.notification.delivery_receipt import DeliveryReceipt
from notification_service.domain.model.notification.delivery_status import DeliveryStatus
from tests.support.notifications import START, a_notification


class RecordingDatabase:
    def __init__(self, *answers: list[dict[str, Any]]) -> None:
        self.statements: list[tuple[str, tuple[Any, ...]]] = []
        self._answers = list(answers)

    async def execute(self, query: str, parameters: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        self.statements.append((" ".join(query.split()), parameters))
        return self._answers.pop(0) if self._answers else []


def stored_row(notification) -> dict[str, Any]:
    columns = [column.strip() for column in NOTIFICATION_COLUMNS.split(",")]
    row = dict(zip(columns, NotificationRowMapper().parameters(notification), strict=True))
    row["correlation"] = json.loads(row["correlation"])
    return row


def repository(database: RecordingDatabase) -> PostgresNotificationRepository:
    return PostgresNotificationRepository(
        database, "notification.notifications", NotificationRowMapper()
    )


def test_a_notification_comes_back_from_its_row() -> None:
    sent = a_notification().sending("#alerts", START).sent(DeliveryReceipt("1712.0001"), START)

    assert NotificationRowMapper().notification(stored_row(sent)) == sent


async def test_registering_inserts_only_when_absent() -> None:
    database = RecordingDatabase([{"id": "n-1"}], [])

    first = await repository(database).register(a_notification())
    again = await repository(database).register(a_notification())

    assert (first, again) == (True, False)
    assert "ON CONFLICT (id) DO NOTHING RETURNING id" in database.statements[0][0]


async def test_saving_changes_only_a_row_still_in_the_expected_status() -> None:
    database = RecordingDatabase([])
    sending = a_notification().sending("#alerts", START)

    saved = await repository(database).save(sending, DeliveryStatus.PENDING)

    statement, parameters = database.statements[0]
    assert saved is False
    assert statement.endswith("WHERE id = %s AND status = %s RETURNING id")
    assert parameters[-2:] == ("n-1", "PENDING")
    assert "worker" not in statement and "lease_until" not in statement


async def test_listing_filters_by_owner_and_status_newest_first() -> None:
    database = RecordingDatabase([stored_row(a_notification())])

    found = await repository(database).find(
        NotificationQuery(owner="you", status=DeliveryStatus.PENDING, limit=10)
    )

    statement, parameters = database.statements[0]
    assert [n.id for n in found] == ["n-1"]
    assert "WHERE owner = %s AND status = %s ORDER BY requested_at DESC" in statement
    assert parameters == ("you", "PENDING", 10)
