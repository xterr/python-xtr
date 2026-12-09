"""The fixture's routes file: the passkey routes, and a page naming the request's token."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated

from xtr_http_kernel.routing.decorator import as_routes
from xtr_security_core.authentication.token.token_interface import (
    TokenInterface,
)
from xtr_security_http import CurrentToken

if TYPE_CHECKING:
    from collections.abc import Mapping

    from fastapi import APIRouter, FastAPI

__all__ = ["passkeys"]


@as_routes
def passkeys(app: FastAPI, resources: Mapping[str, APIRouter]) -> None:
    """Serve the passkey routes, and the page naming the request's token, if any."""
    app.include_router(resources["webauthn_enrollment"])

    @app.get("/me")
    async def me(
        token: Annotated[TokenInterface | None, CurrentToken(optional=True)],
    ) -> dict[str, object]:
        return {"token": None if token is None else type(token).__name__}
