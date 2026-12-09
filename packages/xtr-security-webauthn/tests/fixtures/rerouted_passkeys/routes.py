"""The fixture's routes file: the passkey routes moved, one left out, one added, and the page."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, Final

from fastapi import APIRouter
from fastapi.routing import APIRoute
from xtr_http_kernel.routing.decorator import as_routes

# The framework reads the page's annotation at runtime to fill it.
from xtr_security_webauthn.decorator import PasskeyManagement, PasskeyManagementContext
from xtr_security_webauthn.routing import passkey_list, passkey_remove

if TYPE_CHECKING:
    from collections.abc import Mapping

    from fastapi import FastAPI

__all__ = ["MOVED_UNDER", "PLAIN_LIST", "passkeys_elsewhere"]

MOVED_UNDER: Final = "/settings"
"""The prefix the passkey routes are served under."""

PLAIN_LIST: Final = "/plain/passkeys"
"""Where the list is served again, on the firewall running no passkeys."""


@as_routes
def passkeys_elsewhere(app: FastAPI, resources: Mapping[str, APIRouter]) -> None:
    """Serve the passkey routes but the removal under the prefix, the list again, and the page."""
    moved = APIRouter()
    moved.routes.extend(
        route
        for route in resources["webauthn_enrollment"].routes
        if not (isinstance(route, APIRoute) and route.endpoint is passkey_remove)
    )
    app.include_router(moved, prefix=MOVED_UNDER)
    app.add_api_route(PLAIN_LIST, passkey_list, methods=["GET"])

    @app.get(f"{MOVED_UNDER}/passkeys")
    async def page(
        context: Annotated[PasskeyManagementContext, PasskeyManagement()],
    ) -> dict[str, object]:
        return {"paths": dict(context.paths), "passkeys": len(context.passkeys)}
