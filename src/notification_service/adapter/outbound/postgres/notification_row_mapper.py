import json
from collections.abc import Mapping
from typing import Any

from notification_service.domain.model.notification.body_format import BodyFormat
from notification_service.domain.model.notification.delivery_status import DeliveryStatus
from notification_service.domain.model.notification.notification import Notification
from notification_service.domain.model.notification.notification_content import (
    NotificationContent,
)

NOTIFICATION_COLUMNS: str = (
    "id, channel, target, subject, body, format, owner, source, correlation, status, "
    "attempts, last_error, reference, requested_at, updated_at, sent_at"
)
NOTIFICATION_PLACEHOLDERS: str = (
    "%s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s, %s, %s, %s, %s"
)


class NotificationRowMapper:
    def parameters(self, notification: Notification) -> tuple[Any, ...]:
        return (
            notification.id,
            notification.channel,
            notification.target,
            notification.content.subject,
            notification.content.body,
            notification.content.format.value,
            notification.owner,
            notification.source,
            json.dumps(dict(notification.correlation)),
            notification.status.value,
            notification.attempts,
            notification.last_error,
            notification.reference,
            notification.requested_at,
            notification.updated_at,
            notification.sent_at,
        )

    def change_parameters(
        self, notification: Notification, expected: DeliveryStatus
    ) -> tuple[Any, ...]:
        return (
            notification.status.value,
            notification.target,
            notification.attempts,
            notification.last_error,
            notification.reference,
            notification.updated_at,
            notification.sent_at,
            notification.id,
            expected.value,
        )

    def notification(self, row: Mapping[str, Any]) -> Notification:
        return Notification(
            id=row["id"],
            channel=row["channel"],
            target=row["target"],
            content=NotificationContent(
                subject=row["subject"], body=row["body"], format=BodyFormat(row["format"])
            ),
            owner=row["owner"],
            source=row["source"],
            correlation=dict(row["correlation"]),
            status=DeliveryStatus(row["status"]),
            attempts=row["attempts"],
            requested_at=row["requested_at"],
            updated_at=row["updated_at"],
            last_error=row["last_error"],
            reference=row["reference"],
            sent_at=row["sent_at"],
        )
