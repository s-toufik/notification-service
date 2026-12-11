from pathlib import Path

import pytest

from bootstrap.configuration.settings import ProcessSettings
from bootstrap.container.container import Container
from bootstrap.container.notification_container import NotificationContainer
from bootstrap.di.notification_di import NOT_BOOTED

CONFIG = Path(__file__).resolve().parents[3] / "config"


def _container() -> NotificationContainer:
    return NotificationContainer(ProcessSettings("debug", CONFIG))


def test_the_container_honours_the_container_protocol() -> None:
    assert isinstance(_container(), Container)


@pytest.mark.parametrize(
    "use_case",
    [
        "receive_notification",
        "deliver_notification",
        "reap_interrupted_deliveries",
        "get_notification",
        "list_notifications",
        "retry_notification",
    ],
)
def test_use_cases_need_a_booted_container(use_case: str) -> None:
    with pytest.raises(RuntimeError, match=NOT_BOOTED):
        getattr(_container(), use_case)


async def test_the_configured_channels_are_built_from_their_connectors() -> None:
    container = _container()

    channels = container._channels

    assert channels.names == ("slack", "email")
    assert channels.route("slack").channel.target_for(None) == "#homelab"
    assert channels.route("email").channel.target_for("ops@example.com") == "ops@example.com"
    await channels.close()


def test_the_container_is_not_ready_before_it_boots() -> None:
    container = _container()

    assert not container.is_ready
    assert container.actuator.readiness().status_code == 503
