"""Where this application serves the passkey routes.

This file is what registers them: routing is never imported automatically, and deleting it
takes every route down. They live under `/account/passkeys`, behind `IS_AUTHENTICATED_FULLY`
and the family's factor-change guard. None is served at `/account/passkeys` itself — the list
is at `/account/passkeys/list` — so this application's own management page renders there,
beside them, and its script calls the routes by the paths the page's context names. A page
finds each route by the endpoint it calls, so it links to it wherever this file puts it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_http_kernel.routing.decorator import as_routes

if TYPE_CHECKING:
    from collections.abc import Mapping

    from fastapi import APIRouter, FastAPI

__all__ = ["webauthn"]


@as_routes
def webauthn(app: FastAPI, resources: Mapping[str, APIRouter]) -> None:
    """Serve the passkey routes at their default paths."""
    # To leave one out this deployment does not want, filter the resource before
    # including it — passkeys.routes kept but the routes whose .name it drops.
    # To serve them elsewhere, include with a prefix instead — and move the
    # access rule with them — as config/routes/webhook.py shows.
    app.include_router(resources["webauthn_enrollment"])
