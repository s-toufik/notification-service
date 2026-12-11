from pathlib import Path

import pytest

from bootstrap.configuration.settings import DEFAULT_DEPLOYMENT_ENVIRONMENT, ProcessSettings


def test_the_settings_default_to_a_local_debug_run() -> None:
    settings = ProcessSettings.from_environment()

    assert settings == ProcessSettings("debug", Path("./config"), DEFAULT_DEPLOYMENT_ENVIRONMENT)


def test_the_settings_are_read_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "debug")
    monkeypatch.setenv("CONFIGURATION_DIR", "/etc/notification")
    monkeypatch.setenv("DEPLOYMENT_ENVIRONMENT", "homelab")

    settings = ProcessSettings.from_environment()

    assert (settings.configuration_directory, settings.deployment_environment) == (
        Path("/etc/notification"),
        "homelab",
    )
