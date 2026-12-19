"""End-to-end: templates add their nonce and their inline code's hashes to the request's policy.

The served fixture runs inside its own lifespan through ``httpx.ASGITransport``, so the policy is
written by the csp bundle's listener as each response starts, from what the page asked for.
"""

from __future__ import annotations

import re
from dataclasses import replace
from typing import TYPE_CHECKING, override

import httpx
import jinja2
import pytest
from xtr_csp import PolicySealedError, ShaComputer
from xtr_dependency_injection import Bundle, ContainerBuilder, Kernel, as_bundle

from tests.fixtures.bridge_asset_csp_app.app import app
from xtr_jinja.bundle import JinjaBundle, JinjaConfig

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from xtr_dependency_injection.bundle.bundle import AnyBundle

pytestmark = pytest.mark.anyio

NONCE_IN_BODY = re.compile(r'nonce="([^"]+)"')
NONCE_IN_HEADER = re.compile(r"'nonce-([^']+)'")
_SHA = ShaComputer("sha256")


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    """Serve the fixture app inside its lifespan."""
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as opened:
            yield opened


def _directive(policy: str, name: str) -> str:
    """Return the sources of the directive ``name`` of ``policy``."""
    found = next(part for part in policy.split(";") if part.strip().startswith(f"{name} "))
    return found.strip().removeprefix(f"{name} ")


async def test_an_inline_script_is_allowed_by_its_hash(client: httpx.AsyncClient) -> None:
    response = await client.get("/inline")

    script_src = _directive(response.headers["content-security-policy"], "script-src")
    assert f"'{_SHA.compute('go()')}'" in script_src.split()


async def test_an_inline_style_is_allowed_by_its_hash(client: httpx.AsyncClient) -> None:
    response = await client.get("/inline")

    style_src = _directive(response.headers["content-security-policy"], "style-src")
    assert f"'{_SHA.compute('p{color:red}')}'" in style_src.split()


async def test_the_nonce_a_template_writes_is_the_one_the_header_sends(
    client: httpx.AsyncClient,
) -> None:
    response = await client.get("/inline")

    assert NONCE_IN_BODY.findall(response.text) == NONCE_IN_HEADER.findall(
        _directive(response.headers["content-security-policy"], "script-src")
    )


async def test_inline_code_rendered_after_the_policy_left_is_refused() -> None:
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            with pytest.raises(PolicySealedError, match="streamed response"):
                _ = await client.get("/streamed")


@as_bundle("bridge_csp_settings")
class _Settings(Bundle):
    """Keeps nothing compiled on disk."""

    @override
    def prepend_extension(self, builder: ContainerBuilder) -> None:
        builder.prepend_extension_config(JinjaConfig, lambda config: replace(config, cache=False))


def _without_policy() -> Kernel:
    bundles: dict[type[AnyBundle], dict[str, bool]] = {
        JinjaBundle: {"all": True},
        _Settings: {"all": True},
    }
    return Kernel("xtr_jinja", env="test", bundles=bundles, resources=())


async def test_without_the_policy_bundle_an_inline_code_tag_does_not_compile() -> None:
    async with await _without_policy().boot() as booted:
        environment = await booted.container.get(jinja2.Environment)

    with pytest.raises(jinja2.TemplateSyntaxError, match="csp_script"):
        _ = environment.compile("{% csp_script %}<script></script>{% endcsp_script %}")


async def test_without_the_policy_bundle_a_template_asking_the_nonce_is_refused() -> None:
    async with await _without_policy().boot() as booted:
        environment = await booted.container.get(jinja2.Environment)
        template = environment.from_string("{{ csp_nonce('script') }}")

        with pytest.raises(jinja2.UndefinedError, match="csp_nonce"):
            _ = await template.render_async()
