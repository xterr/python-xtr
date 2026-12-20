"""End-to-end: templates write a build's URLs and entry tags, with the nonce the policy sends.

The served fixture runs inside its own lifespan through ``httpx.ASGITransport``, so the kernel the
routes render with is built and booted as it is in production, the csp bundle's listener writing
the policy as each response starts.
"""

from __future__ import annotations

import asyncio
import json
import re
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, override

import httpx
import jinja2
import pytest
from xtr_asset.bundle import AssetBundle
from xtr_csp.bundle import CspBundle
from xtr_dependency_injection import Bundle, ContainerBuilder, Kernel, as_bundle, unit_of_work

from tests.fixtures.bridge_asset_csp_app.app import app
from xtr_jinja import TemplateRendererInterface
from xtr_jinja.bundle import JinjaBundle, JinjaConfig

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from xtr_dependency_injection.bundle.bundle import AnyBundle

pytestmark = pytest.mark.anyio

FIXTURES = Path(__file__).parents[2] / "fixtures"
MANIFEST = FIXTURES / "bridge_asset_csp_app" / "manifest.json"
RELOAD = "tests.fixtures.bridge_asset_reload"
NONCE_IN_BODY = re.compile(r'nonce="([^"]+)"')
NONCE_IN_HEADER = re.compile(r"'nonce-([^']+)'")
TAGS = re.compile(r"<(?:script|link) ")
URLS = re.compile(r'(?:src|href)="([^"]+)"')


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    """Serve the fixture app inside its lifespan."""
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as opened:
            yield opened


async def test_every_entry_tag_carries_the_nonce_the_header_sends(
    client: httpx.AsyncClient,
) -> None:
    response = await client.get("/page")

    nonces = NONCE_IN_BODY.findall(response.text)
    header_nonces = NONCE_IN_HEADER.findall(response.headers["content-security-policy"])
    assert len(nonces) == len(TAGS.findall(response.text)) == 4
    assert set(nonces) == set(header_nonces)
    assert len(set(header_nonces)) == 1


async def test_the_entry_tags_load_the_built_files_styled_first(
    client: httpx.AsyncClient,
) -> None:
    response = await client.get("/page")

    assert URLS.findall(response.text) == [
        "/build/assets/main-A1.css",
        "/build/assets/shared-B2.css",
        "/build/assets/main-A1.js",
        "/build/assets/shared-B2.js",
    ]


def _reloading(manifest: Path, *bundles: type[AnyBundle]) -> Kernel:
    """Return a debug kernel reading ``manifest`` again once a build rewrote it."""
    listed: dict[type[AnyBundle], dict[str, bool]] = {
        JinjaBundle: {"all": True},
        AssetBundle: {"all": True},
    }
    listed.update({bundle: {"all": True} for bundle in bundles})
    return Kernel(
        RELOAD, env="test", debug=True, bundles=listed, environ={"ASSET_MANIFEST": str(manifest)}
    )


def _manifest(file: str) -> str:
    return json.dumps({"src/main.ts": {"file": file, "isEntry": True}})


async def test_a_rebuilt_manifest_reaches_a_template_compiled_before(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.json"
    _ = await asyncio.to_thread(manifest.write_text, _manifest("assets/main-A1.js"))

    async with await _reloading(manifest).boot() as booted:
        renderer = await booted.container.get(TemplateRendererInterface)
        environment = await booted.container.get(jinja2.Environment)
        before = await renderer.render("asset.html.j2")
        compiled = environment.get_template("asset.html.j2")
        _ = await asyncio.to_thread(manifest.write_text, _manifest("assets/main-REBUILT.js"))
        after = await renderer.render("asset.html.j2")
        recompiled = environment.get_template("asset.html.j2") is not compiled

    assert (before, after, recompiled) == (
        "/build/assets/main-A1.js",
        "/build/assets/main-REBUILT.js",
        False,
    )


async def test_without_the_policy_the_entry_tags_carry_no_nonce() -> None:
    async with await _reloading(MANIFEST).boot() as booted, unit_of_work(booted.container):
        environment = await booted.container.get(jinja2.Environment)
        template = environment.from_string("{{ entry_script_tags('src/main.ts') }}")
        rendered = await template.render_async()

    assert URLS.findall(rendered) == ["/build/assets/main-A1.js", "/build/assets/shared-B2.js"]
    assert "nonce" not in rendered


@as_bundle("bridge_asset_settings")
class _Settings(Bundle):
    """Keeps nothing compiled on disk."""

    @override
    def prepend_extension(self, builder: ContainerBuilder) -> None:
        builder.prepend_extension_config(JinjaConfig, lambda config: replace(config, cache=False))


async def test_unconfigured_assets_and_policy_still_give_a_template_its_urls() -> None:
    bundles: dict[type[AnyBundle], dict[str, bool]] = {
        JinjaBundle: {"all": True},
        AssetBundle: {"all": True},
        CspBundle: {"all": True},
        _Settings: {"all": True},
    }
    kernel = Kernel("xtr_jinja", env="test", bundles=bundles, resources=())

    async with await kernel.boot() as booted:
        environment = await booted.container.get(jinja2.Environment)
        rendered = await environment.from_string("{{ asset('logo.png') }}").render_async()

    assert rendered == "/logo.png"


async def test_without_the_asset_bundle_a_template_calling_asset_is_refused() -> None:
    bundles: dict[type[AnyBundle], dict[str, bool]] = {
        JinjaBundle: {"all": True},
        _Settings: {"all": True},
    }
    kernel = Kernel("xtr_jinja", env="test", bundles=bundles, resources=())

    async with await kernel.boot() as booted:
        environment = await booted.container.get(jinja2.Environment)
        template = environment.from_string("{{ asset('src/main.ts') }}")

        with pytest.raises(jinja2.UndefinedError, match="asset"):
            _ = await template.render_async()
