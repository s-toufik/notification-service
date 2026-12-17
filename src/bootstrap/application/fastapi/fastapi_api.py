from collections.abc import AsyncGenerator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware import Middleware
from fastapi.routing import APIRoute, iter_route_contexts
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from pycraftcore.jwt import TokenVerifier
from pycraftcore.logger.port import Logger
from pycraftcore.web.actuator import ACTUATOR_PATH, Actuator
from pycraftcore.web.middleware import BearerTokenMiddleware
from pycraftcore.web.schema import ApiSettings
from pycraftcore.web_fastapi import actuator_router, create_app, detail_handler
from pycraftcore.web_fastapi.app_factory import ExceptionHandler

from bootstrap.application.fastapi.router.notification_router import (
    NOTIFICATIONS_PATH,
    notification_router,
)
from notification_service.application.port.inbound.get_notification_port import (
    GetNotificationPort,
)
from notification_service.application.port.inbound.list_notifications_port import (
    ListNotificationsPort,
)
from notification_service.application.port.inbound.retry_notification_port import (
    RetryNotificationPort,
)
from notification_service.domain.exception.illegal_transition_exception import (
    IllegalTransitionException,
)
from notification_service.domain.exception.notification_not_found_exception import (
    NotificationNotFoundException,
)

EXCEPTION_HANDLERS: dict[int | type[Exception], ExceptionHandler] = {
    NotificationNotFoundException: detail_handler(404),
    IllegalTransitionException: detail_handler(409),
}


def create_fastapi_api(
    api: ApiSettings,
    *,
    lifespan: Callable[[], AbstractAsyncContextManager[None]],
    get: Callable[[], GetNotificationPort],
    notifications: Callable[[], ListNotificationsPort],
    retry: Callable[[], RetryNotificationPort],
    verifier: TokenVerifier,
    required_role: str | None,
    actuator: Actuator,
    logger: Logger,
) -> FastAPI:
    app: FastAPI = create_app(
        api,
        routes=[notification_router(get, notifications, retry), actuator_router(actuator)],
        lifespan=lambda: _logging_routes(lifespan, app, logger),
        middleware=[
            Middleware(
                BearerTokenMiddleware,
                verifier=verifier,
                protected=[f"{api.base_path}{NOTIFICATIONS_PATH}"],
                required_role=required_role,
            )
        ],
        exception_handlers=EXCEPTION_HANDLERS,
    )
    FastAPIInstrumentor.instrument_app(
        app, excluded_urls=ACTUATOR_PATH, exclude_spans=["receive", "send"]
    )
    return app


@asynccontextmanager
async def _logging_routes(
    lifespan: Callable[[], AbstractAsyncContextManager[None]], app: FastAPI, logger: Logger
) -> AsyncGenerator[None]:
    async with lifespan():
        for route in iter_route_contexts(app.routes):
            if isinstance(route.route, APIRoute):
                methods = " ".join(sorted(set(route.methods or ()) - {"OPTIONS", "HEAD"}))
                logger.info(f"Route {methods} {route.path} included")
        yield
