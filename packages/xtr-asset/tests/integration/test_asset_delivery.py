"""An application served through the HTTP kernel hands out the files of its packages itself."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, cast

import httpx
import pytest
from fastapi import FastAPI
from starlette.staticfiles import StaticFiles
from xtr_dependency_injection import Kernel
from xtr_http_kernel import setup
from xtr_http_kernel.bundle import HttpKernelBundle
from xtr_http_kernel.profiler import FileProfilerStorage

from tests.fixtures.app_asset_delivery.listeners import SEEN_HEADER
from tests.support.dist import DIST
from xtr_asset import AssetResponder
from xtr_asset.bundle import AssetBundle

if TYPE_CHECKING:
    import os
    from collections.abc import AsyncGenerator, Mapping
    from pathlib import Path

    from starlette.types import Receive, Scope, Send

pytestmark = pytest.mark.anyio

APP = "tests.fixtures.app_asset_delivery"
PROFILED = "tests.fixtures.app_asset_delivery_profiled"
NOSNIFF = "nosniff"
MAIN = DIST / "assets" / "main-A1.js"


def _application(*resources: str) -> FastAPI:
    app = FastAPI()

    @app.get("/page")
    async def page() -> dict[str, str]:
        return {"page": "application"}

    setup(
        app,
        Kernel(
            APP,
            env="test",
            bundles={HttpKernelBundle: {"all": True}, AssetBundle: {"all": True}},
            resources=(APP, *resources),
        ),
    )
    return app


@asynccontextmanager
async def _client(app: FastAPI, root_path: str = "") -> AsyncGenerator[httpx.AsyncClient]:
    """Serve ``app`` under ``root_path`` for one application life, as a server would."""
    async with app.router.lifespan_context(app) as lifespan_state:
        state = dict(cast("Mapping[str, object] | None", lifespan_state) or {})

        async def server(scope: Scope, receive: Receive, send: Send) -> None:
            scope["state"] = dict(state)
            await app(scope, receive, send)

        transport = httpx.ASGITransport(app=server, root_path=root_path)
        async with httpx.AsyncClient(transport=transport, base_url="http://served.test") as client:
            yield client


async def _get(path: str, headers: Mapping[str, str] | None = None) -> httpx.Response:
    async with _client(_application()) as client:
        return await client.get(path, headers=headers)


async def test_a_built_file_is_handed_out_for_good() -> None:
    response = await _get("/build/assets/main-A1.js")

    assert (response.status_code, response.headers["cache-control"], response.content) == (
        200,
        "public, max-age=31536000, immutable",
        await asyncio.to_thread(MAIN.read_bytes),
    )


async def test_a_source_file_is_not_found_and_never_looked_for(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    looked_up: list[str] = []

    def recording(responder: StaticFiles, path: str) -> tuple[str, os.stat_result | None]:
        looked_up.append(path)
        return StaticFiles.lookup_path(responder, path)

    monkeypatch.setattr(AssetResponder, "lookup_path", recording)

    async with _client(_application()) as client:
        source = await client.get("/build/src/main.ts")
        built = await client.get("/build/assets/main-A1.js")

    assert (source.status_code, built.status_code, looked_up) == (
        404,
        200,
        ["assets/main-A1.js"],
    )


@pytest.mark.parametrize(
    "path", ["/build/%2e%2e/pyproject.toml", "/public/%2e%2e/%2e%2e/%2e%2e/pyproject.toml"]
)
async def test_a_path_climbing_out_of_the_build_is_not_found(path: str) -> None:
    response = await _get(path)

    assert response.status_code == 404


async def test_an_unchanged_file_is_answered_not_modified() -> None:
    async with _client(_application()) as client:
        first = await client.get("/build/assets/main-A1.js")
        response = await client.get(
            "/build/assets/main-A1.js", headers={"if-none-match": first.headers["etag"]}
        )

    assert (response.status_code, response.headers["x-content-type-options"]) == (304, NOSNIFF)


async def test_a_range_of_a_file_is_answered_alone() -> None:
    response = await _get("/build/assets/main-A1.js", headers={"range": "bytes=0-3"})

    assert (response.status_code, response.content) == (
        206,
        (await asyncio.to_thread(MAIN.read_bytes))[:4],
    )


async def test_a_listed_file_of_a_package_never_stored_is_handed_out_so() -> None:
    response = await _get("/public/assets/main-A1.css")

    assert (response.status_code, response.headers["cache-control"]) == (200, "no-store")


@pytest.mark.parametrize(
    ("path", "headers"),
    [
        ("/build/assets/main-A1.js", {}),
        ("/build/assets/main-A1.js", {"range": "bytes=0-3"}),
        ("/build/src/main.ts", {}),
        ("/build/%2e%2e/pyproject.toml", {}),
        ("/build/assets/logo-E5.svg", {}),
        ("/public/assets/main-A1.css", {}),
        ("/public/assets/main-A1.js", {}),
    ],
)
async def test_every_answer_forbids_guessing_its_media_type(
    path: str, headers: Mapping[str, str]
) -> None:
    response = await _get(path, headers=headers)

    assert response.headers["x-content-type-options"] == NOSNIFF


async def test_the_response_listeners_still_run_for_a_handed_out_file() -> None:
    response = await _get("/build/assets/main-A1.js")

    assert response.headers[SEEN_HEADER] == "seen"


async def test_a_path_under_no_delivered_package_is_left_to_the_application() -> None:
    async with _client(_application()) as client:
        page = await client.get("/page")
        static = await client.get("/static/app.css")

    assert (page.json(), static.status_code) == ({"page": "application"}, 404)


async def test_a_file_is_handed_out_under_the_path_the_application_is_served_at() -> None:
    async with _client(_application(), "/shop") as client:
        response = await client.get("/shop/build/assets/main-A1.js")

    assert response.status_code == 200


async def test_with_the_profiler_on_a_handed_out_file_is_profiled_whole(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PROFILER_FOLDER", str(tmp_path))

    async with _client(_application(PROFILED)) as client:
        response = await client.get("/build/assets/main-A1.js")

    token = response.headers["x-debug-token"]
    assert FileProfilerStorage(tmp_path).read(token) is not None
