"""A route served through the HTTP kernel gets URLs placed where its request was sent."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, cast

import httpx
import pytest
from fastapi import FastAPI
from xtr_dependency_injection import Injected, Kernel
from xtr_http_kernel import setup
from xtr_http_kernel.bundle import HttpKernelBundle

# The route's annotation is read at runtime, by the framework and the container.
from xtr_asset import Packages  # noqa: TC001 -- read at runtime, as above
from xtr_asset.bundle import AssetBundle

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Mapping

    from starlette.types import Receive, Scope, Send

pytestmark = pytest.mark.anyio

APP = "tests.fixtures.app_asset"


def _application() -> FastAPI:
    app = FastAPI()

    @app.get("/page")
    async def page(packages: Injected[Packages]) -> dict[str, str]:
        return {
            "app": await packages.url("src/main.ts"),
            "images": await packages.url("images/logo.png", "images"),
        }

    setup(
        app,
        Kernel(
            APP,
            env="test",
            bundles={HttpKernelBundle: {"all": True}, AssetBundle: {"all": True}},
            resources=(APP,),
        ),
    )
    return app


@asynccontextmanager
async def _client(app: FastAPI, root_path: str) -> AsyncGenerator[httpx.AsyncClient]:
    """Serve ``app`` under ``root_path`` for one application life, as a server would."""
    async with app.router.lifespan_context(app) as lifespan_state:
        state = dict(cast("Mapping[str, object] | None", lifespan_state) or {})

        async def server(scope: Scope, receive: Receive, send: Send) -> None:
            scope["state"] = dict(state)
            await app(scope, receive, send)

        transport = httpx.ASGITransport(app=server, root_path=root_path)
        async with httpx.AsyncClient(transport=transport, base_url="https://served.test") as client:
            yield client


async def test_a_url_is_placed_under_the_path_the_application_is_served_at() -> None:
    async with _client(_application(), "/shop") as client:
        response = await client.get("/shop/page")

    assert response.json() == {
        "app": "/shop/build/assets/main-A1.js",
        "images": "https://cdn.example.com/images/logo.9f2c.png",
    }
