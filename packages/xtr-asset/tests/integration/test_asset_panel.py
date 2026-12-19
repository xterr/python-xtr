"""The asset panel, for pages a served application loaded a Vite build's entry into.

Drives a FastAPI application through ``httpx.ASGITransport`` inside its own lifespan, with the
web profiler listed, then reads each request's profile back: as the profiler stored it, and as
its ``asset`` panel and toolbar item show it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast

import httpx
import pytest
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from xtr_dependency_injection import Injected, Kernel
from xtr_http_kernel import setup
from xtr_http_kernel.profiler import FileProfilerStorage
from xtr_jinja import (
    TemplateRendererInterface,  # noqa: TC002 — FastAPI reads the routes' annotations at runtime
)
from xtr_web_profiler.bundle import WebProfilerBundle

from xtr_asset import (  # noqa: TC001 — FastAPI reads the routes' annotations at runtime
    EntryTagRenderer,
    RenderedTags,
)
from xtr_asset.bundle import AssetBundle

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Mapping
    from pathlib import Path

pytestmark = pytest.mark.anyio

APP: Final = "tests.fixtures.app_asset_profiled"


def _application() -> FastAPI:
    app = FastAPI()

    @app.get("/entry", response_class=HTMLResponse)
    async def entry(renderer: Injected[EntryTagRenderer], rendered: Injected[RenderedTags]) -> str:
        """Load the build's entry: its module and its preloads."""
        return await renderer.script_tags("src/main.ts", rendered, None, {})

    @app.get("/page", response_class=HTMLResponse)
    async def page(renderer: Injected[TemplateRendererInterface]) -> str:
        """Load the build's entry and an image of it, from a template."""
        return await renderer.render("page.html.j2")

    setup(
        app,
        Kernel(
            APP,
            env="dev",
            debug=True,
            bundles={WebProfilerBundle: {"all": True}, AssetBundle: {"all": True}},
        ),
    )
    return app


@pytest.fixture(autouse=True)
def profiles(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FileProfilerStorage:
    """Where the application keeps its profiles: a folder of the test's own.

    Set before the application is built, which reads the folder from the environment.
    """
    monkeypatch.setenv("PROFILER_FOLDER", str(tmp_path))
    return FileProfilerStorage(tmp_path)


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    """Serve a fresh application inside its lifespan."""
    app = _application()
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://shop.test") as opened:
            yield opened


def _collected(profiles: FileProfilerStorage, token: str) -> Mapping[str, object]:
    stored = profiles.read(token)
    assert stored is not None
    return stored.get_collector("asset")


async def test_the_panel_shows_the_entry_the_page_loaded(client: httpx.AsyncClient) -> None:
    loaded = await client.get("/entry")

    panel = await client.get(
        f"/_profiler/{loaded.headers['x-debug-token']}", params={"panel": "asset"}
    )

    assert panel.status_code == 200
    assert [
        shown for shown in ("src/main.ts", "/build/assets/main-A1.js") if shown not in panel.text
    ] == []


async def test_the_profile_keeps_each_tag_the_page_wrote(
    client: httpx.AsyncClient, profiles: FileProfilerStorage
) -> None:
    loaded = await client.get("/entry")

    data = _collected(profiles, loaded.headers["x-debug-token"])

    entries = cast("list[Mapping[str, object]]", data["entries"])
    assert [entry["tags"] for entry in entries] == [loaded.text.splitlines()]


async def test_a_template_loads_its_entry_through_the_traced_renderer(
    client: httpx.AsyncClient, profiles: FileProfilerStorage
) -> None:
    loaded = await client.get("/page")

    data = _collected(profiles, loaded.headers["x-debug-token"])

    entries = cast("list[Mapping[str, object]]", data["entries"])
    assert [(entry["kind"], entry["entry"]) for entry in entries] == [
        ("link", "src/main.ts"),
        ("script", "src/main.ts"),
    ]


async def test_a_template_resolves_its_asset_through_the_traced_registry(
    client: httpx.AsyncClient, profiles: FileProfilerStorage
) -> None:
    loaded = await client.get("/page")

    data = _collected(profiles, loaded.headers["x-debug-token"])

    lookups = cast("list[Mapping[str, object]]", data["lookups"])
    logo = {
        "method": "url",
        "path": "src/logo.svg",
        "package": "app",
        "answer": "/build/assets/logo-E5.svg",
    }
    assert logo in lookups


async def test_the_toolbar_holds_the_asset_item(client: httpx.AsyncClient) -> None:
    loaded = await client.get("/entry")

    toolbar = await client.get(f"/_wdt/{loaded.headers['x-debug-token']}")

    assert 'data-xtr-panel="asset"' in toolbar.text
