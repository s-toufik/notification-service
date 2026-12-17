from collections.abc import AsyncIterator, Iterable

import httpx
import pytest
from fastapi.middleware import Middleware
from pycraftcore.jwt import InvalidTokenException, TokenClaims
from pycraftcore.web.middleware import BearerTokenMiddleware
from pycraftcore.web.schema import ApiSettings
from pycraftcore.web_fastapi import create_app

from bootstrap.application.fastapi.fastapi_api import EXCEPTION_HANDLERS
from bootstrap.application.fastapi.router.notification_router import (
    NOTIFICATIONS_PATH,
    notification_router,
)
from notification_service.application.use_case.get_notification import GetNotification
from notification_service.application.use_case.list_notifications import ListNotifications
from notification_service.application.use_case.retry_notification import RetryNotification
from notification_service.domain.model.notification.notification import Notification
from tests.support.notifications import (
    START,
    FakeClock,
    InMemoryNotificationRepository,
    a_notification,
)

SIGNED_IN = {"Authorization": "Bearer you"}


class NamedTokens:
    async def verify(self, token: str) -> TokenClaims:
        if token != "you":
            raise InvalidTokenException("the token is not valid")
        return TokenClaims(subject="a1b2", issued_at=START, username=token)


class Api:
    def __init__(self, stored: Iterable[Notification] = ()) -> None:
        self.repository = InMemoryNotificationRepository(*stored)
        get = GetNotification(self.repository)
        retry = RetryNotification(get, self.repository, FakeClock())
        listing = ListNotifications(self.repository)
        self.app = create_app(
            ApiSettings(title="notification-service", version="test"),
            routes=[notification_router(lambda: get, lambda: listing, lambda: retry)],
            middleware=[
                Middleware(
                    BearerTokenMiddleware, verifier=NamedTokens(), protected=[NOTIFICATIONS_PATH]
                )
            ],
            exception_handlers=EXCEPTION_HANDLERS,
        )


async def _client(api: Api) -> AsyncIterator[httpx.AsyncClient]:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api.app), base_url="http://notification-service"
    ) as client:
        yield client


async def test_a_request_without_a_valid_token_is_refused() -> None:
    async for client in _client(Api()):
        response = await client.get(NOTIFICATIONS_PATH, headers={"Authorization": "Bearer forged"})

        assert response.status_code == 401


async def test_there_is_no_way_to_post_a_notification() -> None:
    async for client in _client(Api()):
        response = await client.post(NOTIFICATIONS_PATH, headers=SIGNED_IN, json={})

        assert response.status_code == 405


async def test_each_user_sees_only_their_notifications() -> None:
    api = Api([a_notification(), a_notification(id="n-2", owner="them")])
    async for client in _client(api):
        listed = await client.get(f"{NOTIFICATIONS_PATH}?status=PENDING", headers=SIGNED_IN)
        theirs = await client.get(f"{NOTIFICATIONS_PATH}/n-2", headers=SIGNED_IN)
        mine = await client.get(f"{NOTIFICATIONS_PATH}/n-1", headers=SIGNED_IN)

        [summary] = listed.json()["notifications"]
        assert (summary["id"], summary["channel"], summary["target"]) == ("n-1", "slack", "#alerts")
        assert "body" not in summary
        assert theirs.status_code == 404
        assert mine.json()["body"].startswith("*All good*")


@pytest.mark.parametrize("query", ["status=LOST", "status=RETRYING", "limit=0", "before=yesterday"])
async def test_a_bad_filter_is_refused(query: str) -> None:
    async for client in _client(Api()):
        response = await client.get(f"{NOTIFICATIONS_PATH}?{query}", headers=SIGNED_IN)

        assert response.status_code == 422


async def test_only_a_failed_notification_can_be_retried() -> None:
    failed = a_notification().sending("#alerts", START).failed("refused", START)
    api = Api([failed, a_notification(id="n-2")])
    async for client in _client(api):
        retried = await client.post(f"{NOTIFICATIONS_PATH}/n-1/retry", headers=SIGNED_IN)
        refused = await client.post(f"{NOTIFICATIONS_PATH}/n-2/retry", headers=SIGNED_IN)

        assert (retried.status_code, retried.json()["status"]) == (202, "PENDING")
        assert refused.status_code == 409
