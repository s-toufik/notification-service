from datetime import timedelta
from typing import Any

import pytest
from pycraftcore.application_configuration.enum import ServerType
from pycraftcore.application_configuration.model import AsgiServer

from bootstrap.configuration.server_parameters import ServerParameters

PARAMETERS: dict[str, Any] = {
    "resource_server": {
        "issuer": "https://sso.example.com/realms/example",
        "jwks_url": "https://sso.example.com/realms/example/certs",
        "audience": "orders-api",
        "required_role": "",
    },
    "worker": "notification-service-0",
    "delivery_workers": "3",
    "delivery_attempts": "4",
    "delivery_retry_delay": "1.5",
    "delivery_lease_seconds": "90",
    "channels": {
        "slack": {
            "kind": "slack",
            "connector": "slack",
            "default_target": "#homelab",
            "allowed_targets": "#homelab, #alerts,",
        },
        "email": {"kind": "email", "connector": "smtp", "allowed_targets": "@example.com"},
    },
}


def server(**overrides: Any) -> AsgiServer:
    return AsgiServer(
        name="notification-service",
        type=ServerType.asgi,
        parameters={**PARAMETERS, **overrides},
    )


def test_the_parameters_read_from_the_environment_are_typed() -> None:
    parameters = ServerParameters.of(server())

    assert (parameters.delivery.worker, parameters.delivery.attempts) == (
        "notification-service-0",
        4,
    )
    assert (parameters.workers, parameters.lease) == (3, timedelta(seconds=90))
    [slack, email] = parameters.channels
    assert (slack.name, slack.kind, slack.connector, slack.default_target) == (
        "slack",
        "slack",
        "slack",
        "#homelab",
    )
    assert slack.allowed_targets == frozenset({"#homelab", "#alerts"})
    assert (email.kind, email.connector, email.allowed_targets) == (
        "email",
        "smtp",
        frozenset({"@example.com"}),
    )


def test_an_empty_default_or_allowed_list_means_none() -> None:
    [slack] = ServerParameters.of(server(channels={"slack": {}})).channels

    assert (slack.kind, slack.connector, slack.default_target, slack.allowed_targets) == (
        "slack",
        "slack",
        None,
        frozenset(),
    )


def test_a_service_without_channels_is_refused() -> None:
    with pytest.raises(ValueError, match="channel"):
        ServerParameters.of(server(channels={}))


def test_a_missing_parameter_is_named() -> None:
    parameters = dict(PARAMETERS)
    del parameters["delivery_attempts"]

    with pytest.raises(KeyError, match="delivery_attempts"):
        ServerParameters.of(
            AsgiServer(name="notification-service", type=ServerType.asgi, parameters=parameters)
        )
