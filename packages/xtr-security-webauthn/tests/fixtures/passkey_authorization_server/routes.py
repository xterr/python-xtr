"""The deployment's routes file: the endpoints of the server and of the provider."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_http_kernel.routing.decorator import as_routes

if TYPE_CHECKING:
    from collections.abc import Mapping

    from fastapi import APIRouter, FastAPI

__all__ = ["authorization_server"]


@as_routes
def authorization_server(app: FastAPI, resources: Mapping[str, APIRouter]) -> None:
    """Serve the server's and the provider's endpoints at their default paths."""
    app.include_router(resources["oauth2_server"])
    app.include_router(resources["openid_connect_server"])
