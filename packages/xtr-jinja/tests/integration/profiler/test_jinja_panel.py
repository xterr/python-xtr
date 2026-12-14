"""The jinja panel, for requests a served application rendered templates for.

Drives a FastAPI application through ``httpx.ASGITransport`` inside its own lifespan, with the
web profiler listed, then reads each request's profile back: as the profiler stored it, and as
its ``jinja`` panel and toolbar item show it.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, cast

import httpx
import pytest
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, StreamingResponse
from xtr_dependency_injection import Injected, Kernel
from xtr_http_kernel import setup
from xtr_http_kernel.profiler import FileProfilerStorage
from xtr_web_profiler.bundle import WebProfilerBundle

from xtr_jinja import (
    TemplateRendererInterface,  # noqa: TC001 — FastAPI reads the routes' annotations at runtime
)

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Iterator, Mapping
    from pathlib import Path

pytestmark = pytest.mark.anyio

APP = "tests.fixtures.profiler_app"

_PAGE_TEMPLATES = {
    "page.html.j2": 1,
    "macros.html.j2": 1,
    "layout.html.j2": 1,
    "item.html.j2": 1,
}


def _application() -> FastAPI:
    app = FastAPI()

    @app.get("/page", response_class=HTMLResponse)
    async def page(renderer: Injected[TemplateRendererInterface]) -> str:
        """Extend the layout, include a template and call a macro twice."""
        return await renderer.render("page.html.j2")

    @app.get("/item", response_class=HTMLResponse)
    async def item(renderer: Injected[TemplateRendererInterface]) -> str:
        return await _twice(renderer, "item.html.j2")

    @app.get("/other", response_class=HTMLResponse)
    async def other(renderer: Injected[TemplateRendererInterface]) -> str:
        return await _twice(renderer, "other.html.j2")

    @app.get("/streamed")
    async def streamed(renderer: Injected[TemplateRendererInterface]) -> StreamingResponse:
        """Render the page as the body is sent, once the response has started."""
        return StreamingResponse(renderer.stream("page.html.j2"), media_type="text/html")

    @app.get("/broken", response_class=HTMLResponse)
    async def broken(renderer: Injected[TemplateRendererInterface]) -> str:
        """Fail half way through the page's body."""
        return await renderer.render("broken.html.j2")

    setup(
        app,
        Kernel(APP, env="dev", debug=True, bundles={WebProfilerBundle: {"all": True}}),
    )
    return app


async def _twice(renderer: TemplateRendererInterface, name: str) -> str:
    """Render ``name`` twice, letting the requests served at once render in between."""
    first = await renderer.render(name)
    await asyncio.sleep(0)
    return first + await renderer.render(name)


@pytest.fixture(autouse=True)
def profiles(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FileProfilerStorage:
    """Where the application keeps its profiles: a folder of the test's own.

    Set before the application is built, which reads the folder from the environment.
    """
    monkeypatch.setenv("PROFILER_TEST_FOLDER", str(tmp_path))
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
    return stored.get_collector("jinja")


def _renderings(node: Mapping[str, object]) -> Iterator[Mapping[str, object]]:
    for child in cast("list[Mapping[str, object]]", node["children"]):
        yield child
        yield from _renderings(child)


async def test_the_profile_counts_what_the_page_rendered(
    client: httpx.AsyncClient, profiles: FileProfilerStorage
) -> None:
    page = await client.get("/page")

    data = _collected(profiles, page.headers["x-debug-token"])

    assert data["templates"] == _PAGE_TEMPLATES
    assert (data["template_count"], data["block_count"], data["macro_count"]) == (4, 2, 2)


async def test_the_panel_lists_each_template_the_page_rendered(
    client: httpx.AsyncClient,
) -> None:
    page = await client.get("/page")
    token = page.headers["x-debug-token"]

    panel = await client.get(f"/_profiler/{token}", params={"panel": "jinja"})

    assert panel.status_code == 200
    assert [name for name in _PAGE_TEMPLATES if name not in panel.text] == []
    assert "macros.html.j2::badge" in panel.text


async def test_the_toolbar_holds_the_jinja_item(client: httpx.AsyncClient) -> None:
    page = await client.get("/page")

    toolbar = await client.get(f"/_wdt/{page.headers['x-debug-token']}")

    assert 'data-xtr-panel="jinja"' in toolbar.text


async def test_requests_served_at_once_each_keep_their_own_templates(
    client: httpx.AsyncClient, profiles: FileProfilerStorage
) -> None:
    responses = await asyncio.gather(*(client.get(path) for path in ("/item", "/other") * 3))

    kept = [
        _collected(profiles, response.headers["x-debug-token"])["templates"]
        for response in responses
    ]
    assert kept == [{"item.html.j2": 2}, {"other.html.j2": 2}] * 3


async def test_what_a_streamed_body_renders_is_in_the_profile(
    client: httpx.AsyncClient, profiles: FileProfilerStorage
) -> None:
    streamed = await client.get("/streamed")

    data = _collected(profiles, streamed.headers["x-debug-token"])

    assert "<h1>Books</h1>" in streamed.text
    assert data["templates"] == _PAGE_TEMPLATES


async def test_a_template_failing_half_way_leaves_what_it_rendered_in_the_profile(
    client: httpx.AsyncClient, profiles: FileProfilerStorage
) -> None:
    failed = await client.get("/broken")
    token = profiles.find(None, "/broken", 1, None)[0].token

    data = _collected(profiles, token)
    panel = await client.get(f"/_profiler/{token}", params={"panel": "jinja"})

    assert failed.status_code == 500
    assert data["templates"] == {"broken.html.j2": 1, "layout.html.j2": 1, "item.html.j2": 1}
    profile = cast("Mapping[str, object]", data["profile"])
    assert [each["name"] for each in _renderings(profile) if each["ended"] is None] == []
    assert panel.status_code == 200
    assert "broken.html.j2::body" in panel.text
