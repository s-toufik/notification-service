from datetime import datetime

from pydantic import BaseModel, Field

from notification_service.domain.model.notification.notification import Notification


class NotificationSummarySchema(BaseModel):
    id: str
    channel: str
    target: str | None
    subject: str
    owner: str
    source: str
    correlation: dict[str, str]
    status: str = Field(description="PENDING, SENDING, SENT or FAILED")
    attempts: int
    last_error: str | None
    reference: str | None
    requested_at: datetime
    updated_at: datetime
    sent_at: datetime | None

    @classmethod
    def from_domain(cls, notification: Notification) -> NotificationSummarySchema:
        return cls(
            id=notification.id,
            channel=notification.channel,
            target=notification.target,
            subject=notification.content.subject,
            owner=notification.owner,
            source=notification.source,
            correlation=dict(notification.correlation),
            status=notification.status.value,
            attempts=notification.attempts,
            last_error=notification.last_error,
            reference=notification.reference,
            requested_at=notification.requested_at,
            updated_at=notification.updated_at,
            sent_at=notification.sent_at,
        )


class NotificationSchema(NotificationSummarySchema):
    body: str
    format: str

    @classmethod
    def from_domain(cls, notification: Notification) -> NotificationSchema:
        return cls(
            **NotificationSummarySchema.from_domain(notification).model_dump(),
            body=notification.content.body,
            format=notification.content.format.value,
        )
