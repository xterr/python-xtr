"""Preparing a provider that sends its code first, at the moments its firewall chose, served.

A provider that sends something before it can check a code — a text message,
an email — is prepared once per pending sign-in: when the code form is shown,
always; as the password is proven, with ``prepare_on_login``; as a pending
sign-in is sent to the form, with ``prepare_on_access_denied``. The pending
token records it prepared before the session keeps it, so the form shown again
sends nothing twice.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.fixtures.two_factor_firewalls.config import (
    PREPARE_ON_ACCESS_DENIED_ENV,
    PREPARE_ON_LOGIN_ENV,
)
from tests.support.providers import FakeProvider
from tests.support.served import (
    TWO_FACTOR_FORM_PATH,
    log_in,
    path_of,
    served_application,
    serving,
    submit_code,
)

if TYPE_CHECKING:
    from contextlib import AbstractAsyncContextManager

    import httpx

pytestmark = pytest.mark.anyio


@pytest.fixture
def provider() -> FakeProvider:
    """The provider ``ada`` enrolled in, which sends its code first."""
    return FakeProvider(preparation=True)


def _served(
    provider: FakeProvider,
    env: str = "test",
) -> AbstractAsyncContextManager[httpx.AsyncClient]:
    """Serve the fixture's application, built in ``env``, with ``provider`` as its ``totp``."""
    return serving(served_application(env), {(FakeProvider, "totp"): provider})


async def test_the_provider_is_prepared_when_the_form_is_first_shown(
    provider: FakeProvider,
) -> None:
    async with _served(provider) as client:
        _ = await log_in(client)
        before = list(provider.prepared)
        _ = await client.get(TWO_FACTOR_FORM_PATH)

    assert before == []
    assert provider.prepared == ["ada"]


async def test_the_form_shown_again_prepares_nothing_twice(provider: FakeProvider) -> None:
    async with _served(provider) as client:
        _ = await log_in(client)
        for _visit in range(3):
            _ = await client.get(TWO_FACTOR_FORM_PATH)

    assert provider.prepared == ["ada"]


async def test_the_code_of_a_prepared_provider_finishes_the_sign_in(
    provider: FakeProvider,
) -> None:
    async with _served(provider) as client:
        _ = await log_in(client)
        _ = await client.get(TWO_FACTOR_FORM_PATH)
        finished = await submit_code(client)

    assert path_of(finished) == "/"


async def test_a_sign_in_sent_to_the_form_prepares_nothing_by_default(
    provider: FakeProvider,
) -> None:
    async with _served(provider) as client:
        _ = await log_in(client)
        sent = await client.get("/account")

    assert path_of(sent) == TWO_FACTOR_FORM_PATH
    assert provider.prepared == []


async def test_the_provider_is_prepared_as_the_password_is_proven_when_told_to(
    provider: FakeProvider,
) -> None:
    async with _served(provider, PREPARE_ON_LOGIN_ENV) as client:
        _ = await log_in(client)
        on_login = list(provider.prepared)
        _ = await client.get(TWO_FACTOR_FORM_PATH)

    assert on_login == ["ada"]
    assert provider.prepared == ["ada"]


async def test_the_provider_is_prepared_as_the_sign_in_is_sent_to_the_form_when_told_to(
    provider: FakeProvider,
) -> None:
    async with _served(provider, PREPARE_ON_ACCESS_DENIED_ENV) as client:
        _ = await log_in(client)
        on_login = list(provider.prepared)
        _ = await client.get("/account")
        sent = list(provider.prepared)
        _ = await client.get(TWO_FACTOR_FORM_PATH)

    assert on_login == []
    assert sent == ["ada"]
    assert provider.prepared == ["ada"]
