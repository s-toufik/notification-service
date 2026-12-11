from collections.abc import Mapping
from typing import Any

from pycraftcore.messaging import Event, MalformedEventException

from notification_service.domain.exception.invalid_notification_exception import (
    InvalidNotificationException,
)
from notification_service.domain.model.notification.body_format import BodyFormat
from notification_service.domain.model.notification.notification_content import (
    NotificationContent,
)
from notification_service.domain.model.notification.notification_request import (
    NotificationRequest,
)


class NotificationRequestReader:
    def read(self, event: Event) -> NotificationRequest:
        data: Mapping[str, Any] = event.data
        try:
            return NotificationRequest(
                id=_notification_id(event),
                channel=_text(data, "channel"),
                target=_optional_text(data, "to"),
                content=NotificationContent(
                    subject=_text(data, "subject"),
                    body=_optional_text(data, "body") or "",
                    format=BodyFormat(data.get("format", BodyFormat.MARKDOWN.value)),
                ),
                owner=_text(data, "owner"),
                source=event.source,
                correlation=_correlation(data.get("correlation")),
            )
        except (InvalidNotificationException, ValueError, TypeError) as error:
            raise MalformedEventException(f"{event.type} {event.id}: {error}") from error


def _notification_id(event: Event) -> str:
    if event.subject is None:
        raise InvalidNotificationException("The event subject must be the notification id")
    return event.subject


def _text(data: Mapping[str, Any], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str):
        raise InvalidNotificationException(f"'{key}' must be text")
    return value


def _optional_text(data: Mapping[str, Any], key: str) -> str | None:
    value = data.get(key)
    if value is not None and not isinstance(value, str):
        raise InvalidNotificationException(f"'{key}' must be text")
    return value


def _correlation(value: Any) -> dict[str, str]:
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise InvalidNotificationException("'correlation' must be an object")
    return {str(key): str(item) for key, item in value.items()}
