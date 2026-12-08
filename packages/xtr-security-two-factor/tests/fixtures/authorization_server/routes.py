"""The deployment's routes file: the endpoints of the server, the provider's, and the step's."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_http_kernel.routing.decorator import as_routes

if TYPE_CHECKING:
    from collections.abc import Mapping

    from fastapi import APIRouter, FastAPI

__all__ = ["authorization_server"]


@as_routes
def authorization_server(app: FastAPI, resources: Mapping[str, APIRouter]) -> None:
    """Serve every endpoint the listed bundles contribute, at its default path.

    The step's own routes answer 404 wherever the feature behind one is off,
    so every environment serves them.
    """
    for name in ("oauth2_server", "openid_connect_server", "two_factor", "two_factor_enrollment"):
        router = resources.get(name)
        if router is not None:
            app.include_router(router)
