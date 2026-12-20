"""Driving a set-up application the way a server does.

The ASGI transport drives the application directly, so nothing runs the
lifespan or copies its state into each connection's scope the way a server
does. :func:`serving` is that server: it enters the application's lifespan,
bridges the yielded state into every request, and hands out a client.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, cast

import httpx

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Mapping

    from fastapi import FastAPI
    from starlette.types import Receive, Scope, Send

__all__ = ["serving"]


@asynccontextmanager
async def serving(app: FastAPI) -> AsyncGenerator[httpx.AsyncClient]:
    """Serve ``app`` for one application life and yield a client driving it.

    The client hands back what was answered to a failure the application
    raised, as a browser would see it, rather than raising the failure.
    """
    async with app.router.lifespan_context(app) as lifespan_state:
        state = dict(cast("Mapping[str, object] | None", lifespan_state) or {})

        async def server(scope: Scope, receive: Receive, send: Send) -> None:
            scope["state"] = dict(state)
            await app(scope, receive, send)

        transport = httpx.ASGITransport(app=server, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://served.test") as client:
            yield client
