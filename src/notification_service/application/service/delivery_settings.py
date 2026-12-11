from dataclasses import dataclass

MAX_DELIVERY_ATTEMPTS: int = 10


@dataclass(frozen=True, slots=True)
class DeliverySettings:
    worker: str
    attempts: int
    retry_delay: float

    def __post_init__(self) -> None:
        if not self.worker.strip():
            raise ValueError("A delivery worker needs a name")
        if not 1 <= self.attempts <= MAX_DELIVERY_ATTEMPTS:
            raise ValueError(f"attempts must be between 1 and {MAX_DELIVERY_ATTEMPTS}")
        if self.retry_delay < 0:
            raise ValueError("retry_delay cannot be negative")

    def delay_after(self, attempt: int) -> float:
        return self.retry_delay * 2 ** (attempt - 1)
