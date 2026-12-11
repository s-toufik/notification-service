from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DeliveryReceipt:
    reference: str | None = None
