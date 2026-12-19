"""A connection served the way a route serves one, built by hand."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from starlette.applications import Starlette
from starlette.requests import HTTPConnection
from xtr_dependency_injection import Kernel
from xtr_dependency_injection.integration.fastapi import attach, provider, request_scope

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

    from starlette.types import Scope

__all__ = ["serving"]


@asynccontextmanager
async def serving(scope: Scope, *, published: bool = True) -> AsyncGenerator[None]:
    """Serve ``scope``: open the container scope of its request and publish its connection.

    The connection is published the way a route's marker publishes it — by
    resolving one — so whatever reads it goes through the container's own seam,
    not a stand-in. With ``published=False`` the request's scope is open and
    nothing is published: a route that declared no marker.
    """
    app = Starlette()
    attach(app, Kernel(__name__, env="test", bundles={}, resources=()).build())
    async with request_scope(app, scope):
        if published:
            _ = await provider("param", "kernel.debug")(HTTPConnection(scope))
        yield
