"""Codes from an authenticator app, served: enrolling one, then signing in with its codes.

The fixture's application offers the package's own authenticator-app factor in
its ``real_factors`` environment, kept in this process. A user signs in with a
password, enrols an app through the application's pages, and from then on is
asked for its code after the password — each code good once.
"""

from __future__ import annotations

import base64
from datetime import timedelta
from typing import TYPE_CHECKING, Final, cast
from urllib.parse import parse_qs, urlsplit

import pytest
from xtr_clock import Clock, MockClock

from tests.fixtures.two_factor_firewalls.config import REAL_FACTORS_ENV, TOTP_ISSUER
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

#: The length of one time step of the app's codes.
_PERIOD: Final = timedelta(seconds=30)


@pytest.fixture
def clock() -> MockClock:
    """Freeze the application's clock at the current instant, for a test to move."""
    return MockClock()


@pytest.fixture
async def client(clock: MockClock) -> AsyncIterator[httpx.AsyncClient]:
    """Serve the fixture's application offering the package's factors, on the test's clock."""
    async with serving(served_application(REAL_FACTORS_ENV), {Clock: Clock(clock)}) as served:
        yield served


async def _enrol(client: httpx.AsyncClient, clock: MockClock) -> bytes:
    """Sign ada in, enrol an app for her, confirm it, sign her out; return the app's secret."""
    _ = await log_in(client)
    begun = await client.post("/account/totp")
    assert begun.status_code == 200, begun.text
    shown = cast("dict[str, str]", begun.json())
    secret = base64.b32decode(shown["secret"] + "=" * (-len(shown["secret"]) % 8))
    confirmed = await client.post(
        "/account/totp/confirm",
        json={"code": code_at(clock.now(), secret)},
    )
    assert confirmed.json() == {"confirmed": True}
    _ = await client.get("/logout")
    return secret


def _error_shown(form: httpx.Response) -> object:
    assert form.status_code == 200, form.text
    return cast("dict[str, object]", form.json())["error"]


async def test_a_user_with_no_app_signs_in_with_the_password_alone(
    client: httpx.AsyncClient,
) -> None:
    signed_in = await log_in(client)

    assert path_of(signed_in) == "/"


async def test_beginning_an_enrolment_shows_the_uri_an_app_scans(
    client: httpx.AsyncClient,
) -> None:
    _ = await log_in(client)

    begun = await client.post("/account/totp")

    shown = cast("dict[str, str]", begun.json())
    parts = urlsplit(shown["uri"])
    assert parts.scheme == "otpauth"
    assert parts.path == "/Fixture%20Shop:ada"
    assert parse_qs(parts.query) == {"secret": [shown["secret"]], "issuer": [TOTP_ISSUER]}


async def test_an_enrolment_never_confirmed_asks_for_no_code(
    client: httpx.AsyncClient,
) -> None:
    _ = await log_in(client)
    _ = await client.post("/account/totp")
    _ = await client.get("/logout")

    signed_in = await log_in(client)

    assert path_of(signed_in) == "/"


async def test_once_enrolled_the_password_alone_leads_only_to_the_code_form(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _enrol(client, clock)

    _ = await log_in(client)
    home = await client.get("/")
    form = await client.get(TWO_FACTOR_FORM_PATH)

    assert path_of(home) == TWO_FACTOR_FORM_PATH
    assert cast("dict[str, object]", form.json())["provider"] == "totp"


async def test_the_apps_code_finishes_the_sign_in(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    secret = await _enrol(client, clock)
    clock.sleep(_PERIOD.total_seconds())
    _ = await log_in(client)

    finished = await submit_code(client, code_at(clock.now(), secret))
    home = await client.get("/")

    assert path_of(finished) == "/"
    assert home.json()["token"] == "UsernamePasswordToken"
    assert home.json()["proofs"] == ["otp", "pwd"]


async def test_the_code_that_confirmed_the_enrolment_signs_nobody_in(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    secret = await _enrol(client, clock)
    _ = await log_in(client)

    refused = await submit_code(client, code_at(clock.now(), secret))

    assert path_of(refused) == TWO_FACTOR_FORM_PATH
    assert _error_shown(await client.get(TWO_FACTOR_FORM_PATH)) == (
        "This verification code has already been used."
    )


async def test_a_code_that_finished_a_sign_in_is_refused_the_second_time(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    secret = await _enrol(client, clock)
    clock.sleep(_PERIOD.total_seconds())
    code = code_at(clock.now(), secret)
    _ = await log_in(client)
    _ = await submit_code(client, code)
    _ = await client.get("/logout")
    _ = await log_in(client)

    refused = await submit_code(client, code)
    home = await client.get("/")

    assert path_of(refused) == TWO_FACTOR_FORM_PATH
    assert _error_shown(await client.get(TWO_FACTOR_FORM_PATH)) == (
        "This verification code has already been used."
    )
    assert path_of(home) == TWO_FACTOR_FORM_PATH


async def test_a_wrong_code_is_refused(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _enrol(client, clock)
    _ = await log_in(client)

    refused = await submit_code(client, "000000")

    assert path_of(refused) == TWO_FACTOR_FORM_PATH
    assert _error_shown(await client.get(TWO_FACTOR_FORM_PATH)) == (
        "The verification code is not valid."
    )


async def test_a_code_of_the_step_before_still_signs_in(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    secret = await _enrol(client, clock)
    clock.sleep(2 * _PERIOD.total_seconds())
    _ = await log_in(client)

    finished = await submit_code(client, code_at(clock.now() - _PERIOD, secret))

    assert path_of(finished) == "/"


async def test_an_app_begun_again_and_abandoned_leaves_the_old_app_asked_for(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    working = await _enrol(client, clock)
    clock.sleep(_PERIOD.total_seconds())
    _ = await log_in(client)
    _ = await submit_code(client, code_at(clock.now(), working))
    begun = await client.post("/account/totp")
    assert begun.status_code == 200, begun.text
    _ = await client.get("/logout")
    clock.sleep(_PERIOD.total_seconds())

    _ = await log_in(client)
    asked = await client.get("/")
    finished = await submit_code(client, code_at(clock.now(), working))

    assert path_of(asked) == TWO_FACTOR_FORM_PATH
    assert path_of(finished) == "/"
