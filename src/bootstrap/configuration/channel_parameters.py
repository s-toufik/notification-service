from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

TARGET_SEPARATOR: str = ","


@dataclass(frozen=True, slots=True)
class ChannelParameters:
    name: str
    kind: str
    connector: str
    default_target: str | None
    allowed_targets: frozenset[str]

    @classmethod
    def of(cls, name: str, raw: Mapping[str, Any]) -> ChannelParameters:
        kind = str(raw.get("kind") or name).strip()
        connector = str(raw.get("connector") or name).strip()
        default_target = str(raw.get("default_target") or "").strip() or None
        allowed = str(raw.get("allowed_targets") or "")
        return cls(
            name=name,
            kind=kind,
            connector=connector,
            default_target=default_target,
            allowed_targets=frozenset(
                entry.strip() for entry in allowed.split(TARGET_SEPARATOR) if entry.strip()
            ),
        )
