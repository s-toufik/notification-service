import re
from dataclasses import dataclass

from notification_service.domain.constant.email_targets import (
    EMAIL_ADDRESS_PATTERN,
    EMAIL_DOMAIN_PATTERN,
)
from notification_service.domain.model.channel.channel import Channel


@dataclass(frozen=True, kw_only=True, slots=True)
class EmailChannel(Channel):
    def accepts(self, target: str) -> bool:
        return bool(re.fullmatch(EMAIL_ADDRESS_PATTERN, target))

    def allows(self, target: str) -> bool:
        if not self.allowed_targets:
            return True
        address = target.lower()
        domain = address[address.rindex("@") :]
        allowed = {entry.lower() for entry in self.allowed_targets}
        return address in allowed or domain in allowed

    def is_allowance(self, entry: str) -> bool:
        return self.accepts(entry) or bool(re.fullmatch(EMAIL_DOMAIN_PATTERN, entry))
