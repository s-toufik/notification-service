from collections.abc import Callable

from pycraftcore.application_configuration import ApplicationConfiguration
from pycraftcore.chat.adapter import SlackChatClient
from pycraftcore.mail.adapter import SmtpMailClient

from bootstrap.configuration.channel_parameters import ChannelParameters
from notification_service.adapter.outbound.connector.chat.chat_notification_connector import (
    ChatNotificationConnector,
)
from notification_service.adapter.outbound.connector.mail.mail_notification_connector import (
    MailNotificationConnector,
)
from notification_service.application.service.notification_channels import ChannelRoute
from notification_service.domain.model.channel.email_channel import EmailChannel
from notification_service.domain.model.channel.slack_channel import SlackChannel

type RouteBuilder = Callable[[ChannelParameters, ApplicationConfiguration], ChannelRoute]


def _slack(parameters: ChannelParameters, configuration: ApplicationConfiguration) -> ChannelRoute:
    connector = configuration.connector.chat(parameters.connector)
    if connector.engine != "slack":
        raise ValueError(f"Channel {parameters.name}: {connector.name} is not a Slack connector")
    return ChannelRoute(
        SlackChannel(
            name=parameters.name,
            default_target=parameters.default_target,
            allowed_targets=parameters.allowed_targets,
        ),
        ChatNotificationConnector(SlackChatClient.of(connector)),
    )


def _email(parameters: ChannelParameters, configuration: ApplicationConfiguration) -> ChannelRoute:
    connector = configuration.connector.mail(parameters.connector)
    return ChannelRoute(
        EmailChannel(
            name=parameters.name,
            default_target=parameters.default_target,
            allowed_targets=parameters.allowed_targets,
        ),
        MailNotificationConnector(SmtpMailClient.of(connector)),
    )


CHANNEL_KINDS: dict[str, RouteBuilder] = {"slack": _slack, "email": _email}


class ChannelFactory:
    def __init__(self, configuration: ApplicationConfiguration) -> None:
        self._configuration = configuration

    def route(self, parameters: ChannelParameters) -> ChannelRoute:
        try:
            build = CHANNEL_KINDS[parameters.kind]
        except KeyError:
            known = ", ".join(CHANNEL_KINDS)
            raise ValueError(
                f"Channel {parameters.name}: kind {parameters.kind!r} is not one of {known}"
            ) from None
        return build(parameters, self._configuration)
