"""Two firewalls sharing one security context, each running the second step.

The fixture's ``other`` firewall reads the security context of ``main``: a
sign-in made on either is the other's too. A sign-in pending on one must be held
back on the other as well — the other's pages open to anyone signed in among
them — and either firewall's step finishes it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.fixtures.two_factor_firewalls.config import SHARED_CONTEXT_ENV
from tests.support.providers import FakeProvider
from tests.support.served import log_in, path_of, served_application, serving, submit_code

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    import httpx

pytestmark = pytest.mark.anyio


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    """Serve the fixture's application with two firewalls sharing one context."""
    async with serving(
        served_application(SHARED_CONTEXT_ENV),
        {(FakeProvider, "totp"): FakeProvider()},
    ) as served:
        yield served


async def test_a_sign_in_pending_on_one_firewall_is_held_back_on_the_other(
    client: httpx.AsyncClient,
) -> None:
    _ = await log_in(client)

    sent = await client.get("/other/signed-in")

    assert path_of(sent) == "/other/2fa"


async def test_a_sign_in_pending_on_one_firewall_is_finished_on_the_other(
    client: httpx.AsyncClient,
) -> None:
    _ = await log_in(client)
    _ = await client.get("/other/signed-in")

    finished = await submit_code(client, check_path="/other/2fa_check")
    page = await client.get("/other/signed-in")
    home = await client.get("/")

    assert path_of(finished) == "/other/signed-in"
    assert page.json() == {"user": "ada"}
    assert home.json()["proofs"] == ["otp", "pwd"]


async def test_a_sign_in_begun_on_the_other_firewall_is_held_back_on_the_first(
    client: httpx.AsyncClient,
) -> None:
    _ = await log_in(client, check_path="/other/login_check")

    sent = await client.get("/signed-in")

    assert path_of(sent) == "/2fa"
