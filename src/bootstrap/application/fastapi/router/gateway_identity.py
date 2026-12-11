from typing import Annotated

from fastapi import Depends, Request
from pycraftcore.web.constant import GATEWAY_IDENTITY_STATE
from pycraftcore.web.schema import GatewayIdentity


def _identity(request: Request) -> GatewayIdentity:
    return getattr(request.state, GATEWAY_IDENTITY_STATE)


Identity = Annotated[GatewayIdentity, Depends(_identity)]
