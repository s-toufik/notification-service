import traceback
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from pycraftcore.web.asgi import ASGIApp
from pycraftcore.web.schema import ApiSettings

from bootstrap.application.application_metadata import APPLICATION_VERSION
from bootstrap.application.fastapi.fastapi_api import create_fastapi_api
from bootstrap.configuration.settings import ProcessSettings
from bootstrap.container.notification_container import NotificationContainer


@asynccontextmanager
async def _lifespan(container: NotificationContainer) -> AsyncGenerator[None]:
    try:
        await container.boot()
    except Exception as exception:
        container.logging.critical(
            "Notification container failed to boot:\n"
            + "".join(traceback.format_exception(exception))
        )
        raise

    try:
        yield
    finally:
        await container.stop()


def create_notification_application(settings: ProcessSettings | None = None) -> ASGIApp:
    process_settings = settings or ProcessSettings.from_environment()
    container = NotificationContainer(process_settings)
    server = container.server

    api = ApiSettings(
        title=server.name,
        version=APPLICATION_VERSION,
        base_path=server.base_path,
        root_path=server.root_path,
        docs=server.docs,
        cors_origins=server.cors_origins,
    )
    return create_fastapi_api(
        api,
        lifespan=lambda: _lifespan(container),
        get=lambda: container.get_notification,
        notifications=lambda: container.list_notifications,
        retry=lambda: container.retry_notification,
        verifier=container.token_verifier,
        required_role=container.server_parameters.resource_server.required_role,
        actuator=container.actuator,
        logger=container.logging,
    )
