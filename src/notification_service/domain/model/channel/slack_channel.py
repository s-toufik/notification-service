import re
from dataclasses import dataclass

from notification_service.domain.constant.slack_targets import (
    SLACK_CHANNEL_NAME_PATTERN,
    SLACK_CONVERSATION_ID_PATTERN,
)
from notification_service.domain.model.channel.channel import Channel


@dataclass(frozen=True, kw_only=True, slots=True)
class SlackChannel(Channel):
    def accepts(self, target: str) -> bool:
        return bool(
            re.fullmatch(SLACK_CHANNEL_NAME_PATTERN, target)
            or re.fullmatch(SLACK_CONVERSATION_ID_PATTERN, target)
        )
