"""The deployment's routes file: the endpoints of the server and, when listed, the provider's."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_http_kernel.routing.decorator import as_routes

if TYPE_CHECKING:
    from collections.abc import Mapping

    from fastapi import APIRouter, FastAPI

__all__ = ["authorization_server"]


@as_routes
def authorization_server(app: FastAPI, resources: Mapping[str, APIRouter]) -> None:
    """Serve every endpoint the listed bundles contribute, at its default path."""
    for name in ("oauth2_server", "openid_connect_server"):
        router = resources.get(name)
        if router is not None:
            app.include_router(router)
