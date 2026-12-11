from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType

from notification_service.domain.constant.notification_limits import (
    MAX_CORRELATION_ENTRIES,
    MAX_ID_LENGTH,
    MAX_TARGET_LENGTH,
)
from notification_service.domain.exception.invalid_notification_exception import (
    InvalidNotificationException,
)
from notification_service.domain.model.notification.notification_content import (
    NotificationContent,
)


@dataclass(frozen=True, slots=True)
class NotificationRequest:
    id: str
    channel: str
    target: str | None
    content: NotificationContent
    owner: str
    source: str
    correlation: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.id.strip() or len(self.id) > MAX_ID_LENGTH:
            raise InvalidNotificationException(
                f"A notification id has 1 to {MAX_ID_LENGTH} characters"
            )
        if not self.channel.strip():
            raise InvalidNotificationException("A notification needs a channel")
        if self.target is not None and len(self.target) > MAX_TARGET_LENGTH:
            raise InvalidNotificationException(
                f"A target has at most {MAX_TARGET_LENGTH} characters"
            )
        if not self.owner.strip():
            raise InvalidNotificationException("A notification needs an owner")
        if not self.source.strip():
            raise InvalidNotificationException("A notification needs a source")
        if len(self.correlation) > MAX_CORRELATION_ENTRIES:
            raise InvalidNotificationException(
                f"A notification has at most {MAX_CORRELATION_ENTRIES} correlation entries"
            )
        target = (self.target or "").strip() or None
        correlation = {str(key): str(value) for key, value in self.correlation.items()}
        object.__setattr__(self, "channel", self.channel.strip())
        object.__setattr__(self, "target", target)
        object.__setattr__(self, "correlation", MappingProxyType(correlation))
