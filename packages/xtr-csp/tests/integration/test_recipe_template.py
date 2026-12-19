"""The configuration the recipe writes boots, and so does its starting policy once uncommented."""

from __future__ import annotations

import re
import sys
from importlib.resources import files
from typing import TYPE_CHECKING

import pytest
from fastapi import FastAPI
from starlette.responses import HTMLResponse
from xtr_dependency_injection import Kernel
from xtr_http_kernel import setup

from tests.support.serving import serving
from xtr_csp.bundle import CspBundle

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio

_COMMENTED = re.compile(r"^(?P<indent>\s*)# (?P<code>(enforce=|\s+\"|\}).*)$", re.MULTILINE)


def _written(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, package: str, source: str) -> FastAPI:
    """Write ``source`` as ``package``'s ``config/csp.py`` and serve a page from it."""
    application = tmp_path / package
    (application / "config").mkdir(parents=True)
    _ = (application / "__init__.py").write_text("", encoding="utf-8")
    _ = (application / "config" / "__init__.py").write_text("", encoding="utf-8")
    _ = (application / "config" / "csp.py").write_text(source, encoding="utf-8")
    monkeypatch.setattr(sys, "path", [str(tmp_path), *sys.path])
    app = FastAPI()

    @app.get("/")
    async def home() -> HTMLResponse:
        return HTMLResponse("<p>home</p>")

    setup(app, Kernel(package, env="test", bundles={CspBundle: {"all": True}}))
    return app


def _template() -> str:
    return files("xtr_csp").joinpath("recipe/files/config/csp.py.tmpl").read_text()


async def test_the_written_configuration_forbids_guessing_and_sends_no_policy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    async with serving(_written(tmp_path, monkeypatch, "recipe_app", _template())) as client:
        response = await client.get("/")

    assert response.headers["x-content-type-options"] == "nosniff"
    assert "content-security-policy" not in response.headers


async def test_the_starting_policy_uncommented_is_strict(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = _COMMENTED.sub(r"\g<indent>\g<code>", _template())
    app = _written(tmp_path, monkeypatch, "recipe_app_strict", source)

    async with serving(app) as client:
        response = await client.get("/")

    assert response.headers["content-security-policy"].startswith(
        "default-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
    )
