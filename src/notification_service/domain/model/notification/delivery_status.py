from enum import StrEnum


class DeliveryStatus(StrEnum):
    PENDING = "PENDING"
    SENDING = "SENDING"
    SENT = "SENT"
    FAILED = "FAILED"

    @property
    def settled(self) -> bool:
        return self in (DeliveryStatus.SENT, DeliveryStatus.FAILED)

    def can_become(self, status: DeliveryStatus) -> bool:
        match self:
            case DeliveryStatus.PENDING:
                return status in (DeliveryStatus.SENDING, DeliveryStatus.FAILED)
            case DeliveryStatus.SENDING:
                return status in (
                    DeliveryStatus.SENDING,
                    DeliveryStatus.SENT,
                    DeliveryStatus.FAILED,
                )
            case DeliveryStatus.FAILED:
                return status is DeliveryStatus.PENDING
            case DeliveryStatus.SENT:
                return False
