from dataclasses import dataclass

from notification_service.domain.constant.notification_limits import (
    MAX_BODY_LENGTH,
    MAX_SUBJECT_LENGTH,
)
from notification_service.domain.exception.invalid_notification_exception import (
    InvalidNotificationException,
)
from notification_service.domain.model.notification.body_format import BodyFormat


@dataclass(frozen=True, slots=True)
class NotificationContent:
    subject: str
    body: str
    format: BodyFormat = BodyFormat.MARKDOWN

    def __post_init__(self) -> None:
        subject: str = " ".join(self.subject.split())
        if not subject:
            raise InvalidNotificationException("A notification needs a subject")
        if len(subject) > MAX_SUBJECT_LENGTH:
            raise InvalidNotificationException(
                f"A subject has at most {MAX_SUBJECT_LENGTH} characters"
            )
        if len(self.body) > MAX_BODY_LENGTH:
            raise InvalidNotificationException(f"A body has at most {MAX_BODY_LENGTH} characters")
        object.__setattr__(self, "subject", subject)
