from pathlib import Path

import pytest
from pycraftcore.application_configuration import ApplicationConfiguration

from bootstrap.configuration.channel_parameters import ChannelParameters
from bootstrap.configuration.settings import ProcessSettings
from bootstrap.di.channel_factory import ChannelFactory
from bootstrap.di.notification_di import NotificationDI
from notification_service.domain.model.channel.email_channel import EmailChannel

CONFIG = Path(__file__).resolve().parents[3] / "config"


def configuration() -> ApplicationConfiguration:
    return NotificationDI(ProcessSettings("debug", CONFIG))._configuration


def channel(kind: str, connector: str) -> ChannelParameters:
    return ChannelParameters.of("alerts", {"kind": kind, "connector": connector})


async def test_an_email_channel_is_reached_through_its_mail_connector() -> None:
    route = ChannelFactory(configuration()).route(channel("email", "smtp"))

    assert isinstance(route.channel, EmailChannel)
    assert route.channel.name == "alerts"
    await route.connector.close()


def test_an_unknown_channel_kind_is_a_configuration_error() -> None:
    with pytest.raises(ValueError, match="kind 'pager' is not one of slack, email"):
        ChannelFactory(configuration()).route(channel("pager", "slack"))


def test_a_slack_channel_needs_a_chat_connector() -> None:
    with pytest.raises(KeyError):
        ChannelFactory(configuration()).route(channel("slack", "smtp"))
