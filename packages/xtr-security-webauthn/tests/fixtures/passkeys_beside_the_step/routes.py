"""The fixture's routes file: the passkey routes, the step's routes, and two pages."""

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

__all__ = ["passkeys_beside_the_step"]


@as_routes
def passkeys_beside_the_step(app: FastAPI, resources: Mapping[str, APIRouter]) -> None:
    """Serve the passkey routes, the step's routes, and the user's pages."""
    app.include_router(resources["webauthn_enrollment"])
    app.include_router(resources["two_factor_enrollment"])

    @app.get("/me")
    async def me(token: Annotated[TokenInterface, CurrentToken()]) -> dict[str, object]:
        return {
            "token": type(token).__name__,
            "attributes": dict(token.get_attributes()),
            "proofs": sorted(token.get_authentication_proofs()),
        }

    @app.get("/verified")
    async def verified() -> dict[str, bool]:
        return {"verified": True}
