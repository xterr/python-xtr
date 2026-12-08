"""Trusted browsers, served: trusting one, skipping its step, and every way it stops.

The fixture's application offers an authenticator app and backup codes, and
lets users trust a browser — bound to their factors and their password. Ada
enrols an app, finishes a second step asking to trust the browser, and from
then on signs in from that browser with her password alone: until the trust
ends, her factors change, a copy of the cookie comes back, or a sign-in is
asked for afresh.
"""

from __future__ import annotations

import base64
from datetime import timedelta
from typing import TYPE_CHECKING, Final, cast, final

import httpx
import pytest
from xtr_clock import Clock, MockClock

from tests.fixtures.two_factor_firewalls.config import PASSWORD, TRUSTED_DEVICE_ENV
from tests.fixtures.two_factor_firewalls.listeners import TRUSTED_DEVICE_THEFTS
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

    from fastapi import FastAPI

pytestmark = pytest.mark.anyio

#: The cookie a trusted browser holds.
_COOKIE: Final = "__Host-two_factor_trusted"

#: The length of one time step of the app's codes.
_PERIOD: Final = timedelta(seconds=30)


@final
class _Served:
    """The application, its clock, and the browser driving it."""

    def __init__(self, app: FastAPI, clock: MockClock, client: httpx.AsyncClient) -> None:
        self.app = app
        self.clock = clock
        self.client = client
        self.secret = b""

    def another_browser(self) -> httpx.AsyncClient:
        """Return a browser of its own, holding no cookie yet."""
        transport = httpx.ASGITransport(self.app, raise_app_exceptions=False)
        return httpx.AsyncClient(transport=transport, base_url="https://testserver")

    def code(self) -> str:
        """Return the app's code of a time step no sign-in has used yet."""
        self.clock.sleep(_PERIOD.total_seconds())
        return code_at(self.clock.now(), self.secret)


@pytest.fixture
async def served() -> AsyncIterator[_Served]:
    """Serve the application letting users trust a browser, on a clock the test moves."""
    clock = MockClock()
    app = served_application(TRUSTED_DEVICE_ENV)
    async with serving(app, {Clock: Clock(clock)}) as client:
        yield _Served(app, clock, client)


async def _enrolled(served: _Served) -> None:
    """Sign ada in, enrol an app for her, confirm it, and sign her out."""
    _ = await log_in(served.client)
    served.secret = await _begun_app(served)
    _ = await served.client.get("/logout")


async def _begun_app(served: _Served) -> bytes:
    """Enrol and confirm an app for the signed-in user; return its secret."""
    begun = await served.client.post("/account/totp")
    shown = cast("dict[str, str]", begun.json())
    secret = base64.b32decode(shown["secret"] + "=" * (-len(shown["secret"]) % 8))
    served.clock.sleep(_PERIOD.total_seconds())
    confirmed = await served.client.post(
        "/account/totp/confirm",
        json={"code": code_at(served.clock.now(), secret)},
    )
    assert confirmed.json() == {"confirmed": True}
    return secret


def _trust_cookie(response: httpx.Response) -> str | None:
    """Return the trust cookie ``response`` sets, whole, or ``None`` when it sets none."""
    return next(
        (
            header
            for header in response.headers.get_list("set-cookie")
            if header.startswith(f"{_COOKIE}=")
        ),
        None,
    )


def _value_of(header: str) -> str:
    return header.split(";", 1)[0].split("=", 1)[1]


async def _log_in_presenting(browser: httpx.AsyncClient, cookie: str) -> httpx.Response:
    """Sign ada in on ``browser``, presenting ``cookie`` as the trust cookie — a copy of it."""
    return await browser.post(
        "/login_check",
        data={"_username": "ada", "_password": PASSWORD},
        headers={"Cookie": f"{_COOKIE}={cookie}"},
    )


async def _trusting(served: _Served) -> httpx.Response:
    """Enrol ada, then finish a second step asking to trust the browser; return the answer."""
    await _enrolled(served)
    _ = await log_in(served.client)
    return await submit_code(served.client, served.code(), trusted=True)


async def _signs_in_with_the_password_alone(client: httpx.AsyncClient) -> bool:
    """Sign ada in on ``client``, and tell whether no code was asked."""
    _ = await log_in(client)
    home = await client.get("/")
    if home.status_code == 200:
        return True
    assert path_of(home) == TWO_FACTOR_FORM_PATH
    return False


async def _signed_in_again(served: _Served) -> bool:
    _ = await served.client.get("/logout")
    return await _signs_in_with_the_password_alone(served.client)


async def test_the_code_form_offers_to_trust_the_browser(served: _Served) -> None:
    await _enrolled(served)
    _ = await log_in(served.client)

    form = await served.client.get(TWO_FACTOR_FORM_PATH)

    assert form.json()["trusted_option"] is True


async def test_the_cookie_survives_the_redirect_the_finished_step_answers_with(
    served: _Served,
) -> None:
    finished = await _trusting(served)

    assert path_of(finished) == "/"
    assert _trust_cookie(finished) is not None


async def test_the_cookie_is_a_secure_host_cookie_out_of_the_pages_reach(served: _Served) -> None:
    header = _trust_cookie(await _trusting(served))

    assert header is not None
    attributes = [part.strip().lower() for part in header.split(";")[1:]]
    assert "path=/" in attributes
    assert "secure" in attributes
    assert "httponly" in attributes
    assert "samesite=lax" in attributes
    assert not any(attribute.startswith("domain=") for attribute in attributes)
    assert any(attribute.startswith("max-age=") for attribute in attributes)


async def test_a_step_finished_without_asking_trusts_nothing(served: _Served) -> None:
    await _enrolled(served)
    _ = await log_in(served.client)

    finished = await submit_code(served.client, served.code())

    assert _trust_cookie(finished) is None
    assert not await _signed_in_again(served)


async def test_the_trusted_browser_signs_in_with_the_password_alone(served: _Served) -> None:
    _ = await _trusting(served)

    assert await _signed_in_again(served)


async def test_a_sign_in_the_browser_let_past_its_step_proved_the_password_alone(
    served: _Served,
) -> None:
    _ = await _trusting(served)
    _ = await _signed_in_again(served)

    shown = cast("dict[str, object]", (await served.client.get("/account/sign-in")).json())

    assert shown == {"trusted_device": True, "proofs": ["pwd"]}


async def test_a_sign_in_finishing_its_step_is_not_marked(served: _Served) -> None:
    _ = await _trusting(served)

    shown = cast("dict[str, object]", (await served.client.get("/account/sign-in")).json())

    assert shown == {"trusted_device": None, "proofs": ["otp", "pwd"]}


async def test_another_browser_still_owes_the_code(served: _Served) -> None:
    _ = await _trusting(served)

    async with served.another_browser() as browser:
        assert not await _signs_in_with_the_password_alone(browser)


async def test_honouring_the_browser_hands_it_a_new_cookie(served: _Served) -> None:
    first = _trust_cookie(await _trusting(served))
    _ = await served.client.get("/logout")

    honoured = await log_in(served.client)

    rotated = _trust_cookie(honoured)
    assert first is not None
    assert rotated is not None
    assert _value_of(rotated) != _value_of(first)
    assert _value_of(rotated).split(".")[0] == _value_of(first).split(".")[0]


async def test_a_second_tab_presenting_the_replaced_cookie_within_a_minute_is_honoured(
    served: _Served,
) -> None:
    first = _trust_cookie(await _trusting(served))
    assert first is not None
    _ = await served.client.get("/logout")
    _ = await log_in(served.client)
    served.clock.sleep(30)

    async with served.another_browser() as second_tab:
        answered = await _log_in_presenting(second_tab, _value_of(first))
        home = await second_tab.get("/")

    assert home.status_code == 200
    assert _trust_cookie(answered) is None


async def test_the_replaced_cookie_coming_back_later_forgets_every_trust_of_the_user(
    served: _Served,
) -> None:
    TRUSTED_DEVICE_THEFTS.clear()
    first = _trust_cookie(await _trusting(served))
    assert first is not None
    _ = await served.client.get("/logout")
    _ = await log_in(served.client)
    served.clock.sleep(61)

    async with served.another_browser() as thief:
        answered = await _log_in_presenting(thief, _value_of(first))
        home = await thief.get("/")

    cleared = _trust_cookie(answered)
    assert path_of(home) == TWO_FACTOR_FORM_PATH
    assert cleared is not None
    assert "max-age=0" in cleared.lower()
    assert TRUSTED_DEVICE_THEFTS == ["ada"]
    assert not await _signed_in_again(served)


async def test_an_ended_trust_asks_for_the_code_again_and_clears_the_cookie(
    served: _Served,
) -> None:
    _ = await _trusting(served)
    _ = await served.client.get("/logout")
    served.clock.sleep(timedelta(days=15).total_seconds())

    answered = await log_in(served.client)
    home = await served.client.get("/")

    cleared = _trust_cookie(answered)
    assert path_of(home) == TWO_FACTOR_FORM_PATH
    assert cleared is not None
    assert "max-age=0" in cleared.lower()


async def test_replacing_the_app_ends_every_trust(served: _Served) -> None:
    _ = await _trusting(served)

    served.secret = await _begun_app(served)

    assert not await _signed_in_again(served)


async def test_issuing_new_backup_codes_ends_every_trust(served: _Served) -> None:
    _ = await _trusting(served)

    issued = await served.client.post("/account/backup-codes")

    assert issued.status_code == 200
    assert not await _signed_in_again(served)


async def test_a_sign_in_asked_for_afresh_owes_the_code_and_spends_no_trust(
    served: _Served,
) -> None:
    _ = await _trusting(served)
    _ = await served.client.get("/logout")
    asked = await served.client.post("/public/re-authentication")
    assert asked.json() == {"asked": True}

    answered = await log_in(served.client)
    home = await served.client.get("/")

    assert path_of(home) == TWO_FACTOR_FORM_PATH
    assert _trust_cookie(answered) is None
    _ = await submit_code(served.client, served.code())
    assert await _signed_in_again(served)


async def test_a_sign_in_asked_for_afresh_and_abandoned_still_owes_the_code(
    served: _Served,
) -> None:
    # The login form ends a re-authentication as its password is proven; the
    # pending step keeps it asked for until the code is, so a password typed
    # again over an abandoned step does not let the trusted browser skip it.
    _ = await _trusting(served)
    _ = await served.client.get("/logout")
    _ = await served.client.post("/public/re-authentication")
    _ = await log_in(served.client)

    answered = await log_in(served.client)
    home = await served.client.get("/")

    assert path_of(home) == TWO_FACTOR_FORM_PATH
    assert _trust_cookie(answered) is None


async def test_where_users_may_trust_no_browser_asking_to_sets_no_cookie() -> None:
    async with serving(served_application()) as client:
        _ = await log_in(client)
        form = await client.get(TWO_FACTOR_FORM_PATH)
        finished = await submit_code(client, trusted=True)

    assert form.json()["trusted_option"] is False
    assert _trust_cookie(finished) is None
