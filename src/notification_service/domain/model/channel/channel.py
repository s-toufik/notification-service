from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from notification_service.domain.exception.target_not_allowed_exception import (
    TargetNotAllowedException,
)


@dataclass(frozen=True, kw_only=True, slots=True)
class Channel(ABC):
    name: str
    default_target: str | None = None
    allowed_targets: frozenset[str] = field(default_factory=frozenset)

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("A channel needs a name")
        if self.default_target is not None and not self.accepts(self.default_target):
            raise ValueError(
                f"Channel {self.name}: {self.default_target!r} is not a target it can reach"
            )
        for entry in self.allowed_targets:
            if not self.is_allowance(entry):
                raise ValueError(f"Channel {self.name}: {entry!r} cannot be allowed")
        if self.default_target is not None and not self.allows(self.default_target):
            raise ValueError(f"Channel {self.name}: the default target is not an allowed one")

    def target_for(self, requested: str | None) -> str:
        target = requested or self.default_target
        if target is None:
            raise TargetNotAllowedException(f"Channel {self.name} needs a target")
        if not self.accepts(target):
            raise TargetNotAllowedException(f"Channel {self.name} cannot reach {target!r}")
        if not self.allows(target):
            raise TargetNotAllowedException(f"Channel {self.name} may not post to {target}")
        return target

    def allows(self, target: str) -> bool:
        return not self.allowed_targets or target in self.allowed_targets

    def is_allowance(self, entry: str) -> bool:
        return self.accepts(entry)

    @abstractmethod
    def accepts(self, target: str) -> bool: ...
