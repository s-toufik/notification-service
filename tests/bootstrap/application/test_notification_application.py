from pathlib import Path

from fastapi import FastAPI
from fastapi.routing import iter_route_contexts

from bootstrap.application.notification_application import create_notification_application
from bootstrap.configuration.settings import ProcessSettings

CONFIG = Path(__file__).resolve().parents[3] / "config"


def test_the_application_is_built_from_the_configuration_without_connecting() -> None:
    app = create_notification_application(ProcessSettings("debug", CONFIG))

    assert isinstance(app, FastAPI)
    paths = {context.path for context in iter_route_contexts(app.routes)}
    assert {"/v1/notifications", "/v1/notifications/{notification_id}/retry"} <= paths
    assert not any(path.startswith("/mcp") for path in paths)
