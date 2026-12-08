"""Trusted browsers switched on with their secret left empty, served.

The recipe writes ``TWO_FACTOR_TRUSTED_DEVICE_SECRET`` with no value, and the
application builds and boots without it. Every request of the firewall must be
served as before — the login page above all — and only a sign-in weighing a
browser meets the error naming the setting.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
import pytest

from tests.fixtures.two_factor_firewalls.config import TRUSTED_DEVICE_WITHOUT_SECRET_ENV
from tests.support.served import LOGIN_PATH, log_in, served_application, serving
from xtr_security_two_factor.exception import InvalidConfigurationError

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

pytestmark = pytest.mark.anyio


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    """Serve the application trusting browsers with no secret to hash their cookies with."""
    async with serving(served_application(TRUSTED_DEVICE_WITHOUT_SECRET_ENV)) as served:
        yield served


async def test_the_login_page_is_served_without_the_secret(client: httpx.AsyncClient) -> None:
    page = await client.get(LOGIN_PATH)

    assert page.status_code == 200, page.text


async def test_a_page_open_to_anyone_is_served_without_the_secret(
    client: httpx.AsyncClient,
) -> None:
    page = await client.get("/public")

    assert page.status_code == 200, page.text
    assert page.json() == {"user": None}


async def test_a_sign_in_weighing_a_browser_names_the_missing_secret() -> None:
    app = served_application(TRUSTED_DEVICE_WITHOUT_SECRET_ENV)
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app, raise_app_exceptions=True)
        async with httpx.AsyncClient(transport=transport, base_url="https://testserver") as client:
            with pytest.raises(Exception, match=r"trusted_device\.secret") as refused:
                _ = await log_in(client)

    assert any(isinstance(error, InvalidConfigurationError) for error in _causes(refused.value))


def _causes(error: BaseException) -> list[BaseException]:
    """Return ``error`` and every error that caused it, the outermost first."""
    chain: list[BaseException] = []
    cause: BaseException | None = error
    while cause is not None:
        chain.append(cause)
        cause = cause.__cause__
    return chain
