from collections.abc import Callable
from datetime import datetime
from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Query

from bootstrap.application.fastapi.router.gateway_identity import Identity
from bootstrap.application.fastapi.schema.notification_list_schema import NotificationListSchema
from bootstrap.application.fastapi.schema.notification_schema import NotificationSchema
from notification_service.application.port.inbound.get_notification_port import (
    GetNotificationPort,
)
from notification_service.application.port.inbound.list_notifications_port import (
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    ListNotificationsPort,
    NotificationQuery,
)
from notification_service.application.port.inbound.retry_notification_port import (
    RetryNotificationPort,
)
from notification_service.domain.model.notification.delivery_status import DeliveryStatus

NOTIFICATION_TAG: str = "Notification"
NOTIFICATIONS_PATH: str = "/v1/notifications"
NOTIFICATION_PATH: str = "/{notification_id}"
RETRY_PATH: str = "/{notification_id}/retry"


def notification_router(
    get_notification: Callable[[], GetNotificationPort],
    list_notifications: Callable[[], ListNotificationsPort],
    retry_notification: Callable[[], RetryNotificationPort],
) -> APIRouter:
    router = APIRouter(prefix=NOTIFICATIONS_PATH, tags=[NOTIFICATION_TAG])

    @router.get("")
    async def list_all(
        identity: Identity,
        status: DeliveryStatus | None = None,
        before: datetime | None = None,
        limit: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)] = DEFAULT_PAGE_SIZE,
    ) -> NotificationListSchema:
        query = NotificationQuery(owner=identity.user, status=status, before=before, limit=limit)
        return NotificationListSchema.from_domain(await list_notifications().handle(query))

    @router.get(NOTIFICATION_PATH)
    async def get_one(identity: Identity, notification_id: str) -> NotificationSchema:
        notification = await get_notification().handle(notification_id, identity.user)
        return NotificationSchema.from_domain(notification)

    @router.post(RETRY_PATH, status_code=HTTPStatus.ACCEPTED)
    async def retry(identity: Identity, notification_id: str) -> NotificationSchema:
        notification = await retry_notification().handle(notification_id, identity.user)
        return NotificationSchema.from_domain(notification)

    return router
