"""Two firewalls sharing one security context, each running the second step.

The fixture's ``other`` firewall reads the security context of ``main``: a
sign-in made on either is the other's too. A sign-in pending on one must be held
back on the other as well — the other's pages open to anyone signed in among
them — and either firewall's step finishes it. So the two steps decide alike,
and count the codes submitted on either in one count: a step deciding
otherwise is refused as the application is built.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast

import pytest

from tests.fixtures.two_factor_firewalls.config import (
    CODE_LIMIT,
    SHARED_CONTEXT_ENV,
    SHARED_CONTEXT_ONE_FACTOR_ENV,
)
from tests.support.providers import FakeProvider
from tests.support.served import log_in, path_of, served_application, serving, submit_code
from xtr_security_two_factor.exception import InvalidConfigurationError

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    import httpx

pytestmark = pytest.mark.anyio

#: A code the provider does not accept.
_WRONG_CODE: Final = "000000"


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


async def test_the_codes_submitted_on_either_firewall_count_together(
    client: httpx.AsyncClient,
) -> None:
    # Each firewall finishing the other's sign-in, a count of its own would
    # hand the guesser a fresh set of codes on each.
    _ = await log_in(client)
    for _attempt in range(CODE_LIMIT):
        _ = await submit_code(client, _WRONG_CODE)

    throttled = await submit_code(client, check_path="/other/2fa_check")
    shown = cast("dict[str, object]", (await client.get("/other/2fa")).json())

    assert path_of(throttled) == "/other/2fa"
    assert "Too many failed login attempts" in str(shown["error"])


def test_a_firewall_asking_one_factor_may_not_share_the_context_of_one_asking_every_one() -> None:
    # ``other`` would finish, with one factor, a sign-in ``main`` asks every
    # factor of.
    with pytest.raises(InvalidConfigurationError, match='"multi_factor" differs') as refused:
        _ = served_application(SHARED_CONTEXT_ONE_FACTOR_ENV)

    assert 'True on "main"' in str(refused.value)
    assert 'False on "other"' in str(refused.value)
