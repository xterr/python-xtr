"""Backup codes, served: a user issued a set signs in with one, once.

The fixture's application offers the package's own factors in its
``real_factors`` environment. A backup code finishes a second step an
authenticator app started, so the user enrols an app first, then is issued a
set of codes through the application's page.
"""

from __future__ import annotations

import base64
from typing import TYPE_CHECKING, cast

import pytest
from xtr_clock import Clock, MockClock

from tests.fixtures.two_factor_firewalls.config import REAL_FACTORS_ENV
from tests.fixtures.two_factor_firewalls.listeners import BACKUP_CODES_LEFT
from tests.support.served import (
    TWO_FACTOR_FORM_PATH,
    log_in,
    path_of,
    served_application,
    serving,
    submit_code,
)
from tests.support.totp import code_at

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    import httpx

pytestmark = pytest.mark.anyio


@pytest.fixture
def clock() -> MockClock:
    """Freeze the application's clock at the current instant."""
    return MockClock()


@pytest.fixture
async def client(clock: MockClock) -> AsyncIterator[httpx.AsyncClient]:
    """Serve the fixture's application offering the package's factors, on the test's clock."""
    BACKUP_CODES_LEFT.clear()
    async with serving(served_application(REAL_FACTORS_ENV), {Clock: Clock(clock)}) as served:
        yield served


async def _issued(client: httpx.AsyncClient, clock: MockClock) -> list[str]:
    """Sign ada in, enrol an app, issue her backup codes, sign her out; return the codes."""
    _ = await log_in(client)
    begun = cast("dict[str, str]", (await client.post("/account/totp")).json())
    secret = base64.b32decode(begun["secret"] + "=" * (-len(begun["secret"]) % 8))
    confirmed = await client.post(
        "/account/totp/confirm",
        json={"code": code_at(clock.now(), secret)},
    )
    assert confirmed.json() == {"confirmed": True}
    issued = await client.post("/account/backup-codes")
    assert issued.status_code == 200, issued.text
    _ = await client.get("/logout")
    return cast("dict[str, list[str]]", issued.json())["codes"]


def _error_shown(form: httpx.Response) -> object:
    assert form.status_code == 200, form.text
    return cast("dict[str, object]", form.json())["error"]


async def test_a_set_of_ten_codes_is_issued(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    codes = await _issued(client, clock)

    assert len(codes) == 10


async def test_a_backup_code_finishes_the_sign_in(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    codes = await _issued(client, clock)
    _ = await log_in(client)

    finished = await submit_code(client, codes[0])
    home = await client.get("/")

    assert path_of(finished) == "/"
    assert home.json()["proofs"] == ["otp", "pwd"]


async def test_a_backup_code_is_read_however_it_is_typed(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    codes = await _issued(client, clock)
    _ = await log_in(client)

    finished = await submit_code(client, codes[0].replace("-", " ").lower())

    assert path_of(finished) == "/"


async def test_a_backup_code_is_refused_the_second_time(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    codes = await _issued(client, clock)
    _ = await log_in(client)
    _ = await submit_code(client, codes[0])
    _ = await client.get("/logout")
    _ = await log_in(client)

    refused = await submit_code(client, codes[0])
    home = await client.get("/")

    assert path_of(refused) == TWO_FACTOR_FORM_PATH
    assert _error_shown(await client.get(TWO_FACTOR_FORM_PATH)) == (
        "The verification code is not valid."
    )
    assert path_of(home) == TWO_FACTOR_FORM_PATH


async def test_each_code_spent_is_announced_with_the_codes_left(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    codes = await _issued(client, clock)
    for code in codes[:2]:
        _ = await log_in(client)
        _ = await submit_code(client, code)
        _ = await client.get("/logout")

    assert BACKUP_CODES_LEFT == [9, 8]
