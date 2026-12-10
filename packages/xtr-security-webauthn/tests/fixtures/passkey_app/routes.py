"""The fixture's routes file: the passkey routes at their default paths, and pages of the user."""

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
    """Serve the passkey routes, as the recipe's routes file does, and the signed-in user's page."""
    app.include_router(resources["webauthn_enrollment"])

    @app.get("/me")
    async def me(token: Annotated[TokenInterface, CurrentToken()]) -> dict[str, object]:
        return {
            "user": token.get_user_identifier(),
            "token": type(token).__name__,
            "attributes": dict(token.get_attributes()),
            "proofs": sorted(token.get_authentication_proofs()),
        }

    @app.get("/verified")
    async def verified() -> dict[str, bool]:
        return {"verified": True}
