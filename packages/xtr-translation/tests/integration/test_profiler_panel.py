"""The translation panel rendered by the web profiler, for a request a served application made."""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
import pytest
from fastapi import FastAPI
from starlette.responses import HTMLResponse
from xtr_dependency_injection import Injected, Kernel
from xtr_http_kernel import setup
from xtr_translation_contracts import (
    TranslatorInterface,  # noqa: TC002 — Injected[...] is read at runtime
)
from xtr_web_profiler.bundle import WebProfilerBundle

from xtr_translation.bundle import TranslationBundle

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio


def _application() -> FastAPI:
    app = FastAPI()

    @app.get("/page")
    async def page(translator: Injected[TranslatorInterface]) -> HTMLResponse:
        greeting = translator.trans("hello", {"%name%": "Ana"}, locale="fr")
        missing = translator.trans("nowhere", locale="fr")
        return HTMLResponse(f"<html><body><p>{greeting} {missing}</p></body></html>")

    setup(
        app,
        Kernel(
            "tests.fixtures.app_translation",
            env="dev",
            debug=True,
            bundles={WebProfilerBundle: {"all": True}, TranslationBundle: {"all": True}},
            resources=("tests.fixtures.app_translation", "tests.fixtures.profiler_on"),
        ),
    )
    return app


async def test_the_panel_lists_what_the_request_translated(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PROFILER_TEST_FOLDER", str(tmp_path))
    app = _application()
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://shop.test") as client:
            page = await client.get("/page")
            token = page.headers["x-debug-token"]
            panel = await client.get(f"/_profiler/{token}", params={"panel": "translation"})
            toolbar = await client.get(f"/_wdt/{token}")

    assert panel.status_code == 200
    assert "Bonjour Ana" in panel.text
    assert "nowhere" in panel.text
    assert 'data-xtr-panel="translation"' in toolbar.text
