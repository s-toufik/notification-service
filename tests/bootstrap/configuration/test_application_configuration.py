from pathlib import Path

import pytest

from bootstrap.configuration.application_configuration import SetApplicationConfiguration
from bootstrap.configuration.settings import ProcessSettings

CONFIG = Path(__file__).resolve().parents[3] / "config"


def test_the_debug_configuration_names_every_connector_and_operation() -> None:
    configuration = SetApplicationConfiguration(ProcessSettings("debug", CONFIG))()

    assert configuration.server.asgi("notification-service").name == "notification-service"
    assert configuration.connector.chat("slack").engine == "slack"
    assert configuration.connector.mail("smtp").security == "starttls"
    assert configuration.operation.topic("notification_requests").dead_letter_topic
    assert (
        configuration.operation.database("notifications_postgresql").collection("notifications")
        == "notification.notifications"
    )


def test_a_missing_directory_is_refused(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        SetApplicationConfiguration(ProcessSettings("debug", tmp_path / "missing"))()
