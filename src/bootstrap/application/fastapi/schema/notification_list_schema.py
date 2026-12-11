from collections.abc import Iterable

from pydantic import BaseModel

from bootstrap.application.fastapi.schema.notification_schema import NotificationSummarySchema
from notification_service.domain.model.notification.notification import Notification


class NotificationListSchema(BaseModel):
    notifications: list[NotificationSummarySchema]

    @classmethod
    def from_domain(cls, notifications: Iterable[Notification]) -> NotificationListSchema:
        return cls(
            notifications=[NotificationSummarySchema.from_domain(item) for item in notifications]
        )
