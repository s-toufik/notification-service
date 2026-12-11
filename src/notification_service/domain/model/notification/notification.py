from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import datetime

from notification_service.domain.constant.notification_limits import MAX_ERROR_LENGTH
from notification_service.domain.exception.illegal_transition_exception import (
    IllegalTransitionException,
)
from notification_service.domain.model.notification.delivery_receipt import DeliveryReceipt
from notification_service.domain.model.notification.delivery_status import DeliveryStatus
from notification_service.domain.model.notification.notification_content import (
    NotificationContent,
)
from notification_service.domain.model.notification.notification_request import (
    NotificationRequest,
)


@dataclass(frozen=True, slots=True)
class Notification:
    id: str
    channel: str
    target: str | None
    content: NotificationContent
    owner: str
    source: str
    correlation: Mapping[str, str]
    status: DeliveryStatus
    attempts: int
    requested_at: datetime
    updated_at: datetime
    last_error: str | None = None
    reference: str | None = None
    sent_at: datetime | None = None

    @classmethod
    def requested(cls, request: NotificationRequest, at: datetime) -> Notification:
        return cls(
            id=request.id,
            channel=request.channel,
            target=request.target,
            content=request.content,
            owner=request.owner,
            source=request.source,
            correlation=request.correlation,
            status=DeliveryStatus.PENDING,
            attempts=0,
            requested_at=at,
            updated_at=at,
        )

    def sending(self, target: str, at: datetime) -> Notification:
        return self._become(DeliveryStatus.SENDING, at, target=target, attempts=self.attempts + 1)

    def sent(self, receipt: DeliveryReceipt, at: datetime) -> Notification:
        return self._become(
            DeliveryStatus.SENT, at, sent_at=at, reference=receipt.reference, last_error=None
        )

    def retrying(self, error: str, at: datetime) -> Notification:
        return self._become(DeliveryStatus.SENDING, at, last_error=error[:MAX_ERROR_LENGTH])

    def failed(self, error: str, at: datetime) -> Notification:
        return self._become(DeliveryStatus.FAILED, at, last_error=error[:MAX_ERROR_LENGTH])

    def resubmitted(self, at: datetime) -> Notification:
        return self._become(DeliveryStatus.PENDING, at, attempts=0, last_error=None)

    def _become(self, status: DeliveryStatus, at: datetime, **changes: object) -> Notification:
        if not self.status.can_become(status):
            raise IllegalTransitionException(
                f"Notification {self.id} cannot go from {self.status} to {status}"
            )
        return replace(self, status=status, updated_at=at, **changes)
