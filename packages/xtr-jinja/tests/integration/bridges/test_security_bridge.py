"""End-to-end: templates read the user, decide roles and mint forgery tokens per request.

Drives the served fixture through ``httpx.ASGITransport`` inside the app's own lifespan, so the
kernel the routes render with is built and booted as it is in production.
"""

from __future__ import annotations

import asyncio
from dataclasses import replace
from typing import TYPE_CHECKING, override

import httpx
import jinja2
import pytest
from xtr_dependency_injection import Bundle, ContainerBuilder, Kernel, as_bundle
from xtr_security.bundle import SecurityBundle

from tests.fixtures.bridge_security_app.app import app, kernel
from xtr_jinja.bundle import JinjaBundle, JinjaConfig
from xtr_jinja.exception import JinjaRuntimeError

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from xtr_dependency_injection.bundle.bundle import AnyBundle

pytestmark = pytest.mark.anyio


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    """Serve the fixture app inside its lifespan."""
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as opened:
            yield opened


def _bearer(token: str) -> dict[str, str]:
    return {"authorization": f"Bearer {token}"}


async def test_an_administrator_is_named_and_granted(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/page", headers=_bearer("root"))

    assert response.text == "root admin=True"


async def test_a_user_is_named_and_refused(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/page", headers=_bearer("alice"))

    assert response.text == "alice admin=False"


async def test_an_anonymous_request_has_no_user(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/page")

    assert response.text == "anonymous admin=False"


async def test_concurrent_requests_each_see_their_own_user(client: httpx.AsyncClient) -> None:
    responses = await asyncio.gather(
        *(client.get("/api/page", headers=_bearer(user)) for user in ("root", "alice") * 5)
    )

    assert [response.text for response in responses] == [
        "root admin=True",
        "alice admin=False",
    ] * 5


async def test_a_form_carries_a_token_the_request_minted(client: httpx.AsyncClient) -> None:
    response = await client.get("/login")

    token = response.text.split('value="', 1)[1].split('"', 1)[0]
    assert response.status_code == 200
    assert len(token) > 20


async def test_outside_a_request_a_template_deciding_a_role_is_refused() -> None:
    async with await kernel.boot() as booted:
        environment = await booted.container.get(jinja2.Environment)
        template = environment.from_string("{{ is_granted('ROLE_ADMIN') }}")

        with pytest.raises(JinjaRuntimeError, match="unit of work"):
            _ = await template.render_async()


@as_bundle("bridge_security_settings")
class _Settings(Bundle):
    """Keeps nothing compiled on disk."""

    @override
    def prepend_extension(self, builder: ContainerBuilder) -> None:
        builder.prepend_extension_config(JinjaConfig, lambda config: replace(config, cache=False))


async def test_without_a_form_asking_for_one_no_token_can_be_minted() -> None:
    bundles: dict[type[AnyBundle], dict[str, bool]] = {
        JinjaBundle: {"all": True},
        SecurityBundle: {"all": True},
        _Settings: {"all": True},
    }
    kernel = Kernel("xtr_jinja", env="test", bundles=bundles, resources=())

    async with await kernel.boot() as booted:
        environment = await booted.container.get(jinja2.Environment)

    assert ("is_granted" in environment.globals, "csrf_token" in environment.globals) == (
        True,
        False,
    )
