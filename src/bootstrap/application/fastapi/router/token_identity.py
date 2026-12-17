from typing import Annotated

from fastapi import Depends, Request
from pycraftcore.jwt import TokenClaims
from pycraftcore.web.constant import TOKEN_CLAIMS_STATE


def _claims(request: Request) -> TokenClaims:
    return getattr(request.state, TOKEN_CLAIMS_STATE)


def _principal(claims: Annotated[TokenClaims, Depends(_claims)]) -> str:
    return claims.principal


CurrentUser = Annotated[str, Depends(_principal)]
