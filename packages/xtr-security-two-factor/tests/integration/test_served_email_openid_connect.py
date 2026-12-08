"""Codes by email end to end: enrolled through the step's routes, proven for an ID token.

The deployment serves the authorization endpoint with the OpenID Connect
provider listed and its prompt step in the login firewall's chain, and offers
codes by email and backup codes through the step's own routes. Ada signs in
with her password — no factor yet, so the sign-in finishes — then enrols her
address and is issued backup codes, as a client speaking JSON. A later sign-in
at the endpoint is held at the code form, which emails her a code; she asks for
another, and the one she types in finishes the sign-in: the ID token says a
one-time password was proven beside the password. A backup code stands in for
the emailed code as well.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Final, cast, final
from urllib.parse import parse_qsl, urlsplit

import httpx
import pytest
from fastapi import FastAPI
from xtr_clock import Clock, MockClock
from xtr_dependency_injection import Kernel
from xtr_http_kernel import setup
from xtr_mailer.bundle import MailerBundle
from xtr_mailer.event import MessageEvents
from xtr_mime import Email
from xtr_security_oauth2_server.bundle import OAuth2ServerBundle
from xtr_security_openid_connect_server.bundle import OpenIdConnectServerBundle

from tests.fixtures.authorization_server.config import EMAIL_PROMPT_ENV
from tests.fixtures.authorization_server.listeners import EMAILS
from tests.fixtures.authorization_server.services import CLIENT_ID, REDIRECT_URI
from tests.support.served import (
    LOGIN_PATH,
    TWO_FACTOR_FORM_PATH,
    log_in,
    path_of,
    route_the_sign_in_forms,
    serving,
    submit_code,
)
from xtr_security_two_factor.bundle import TwoFactorBundle

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Mapping

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.authorization_server"

#: Where ada's codes are sent.
_ADDRESS: Final = "ada@example.com"

#: What the code is read out of an email's text by.
_CODE: Final = re.compile(r"\b(\d{6})\b")

#: What a client proves its code with.
_VERIFIER: Final = "a-code-verifier-long-enough-for-the-standard"

#: The cookie the session's ID travels in.
_SESSION_COOKIE: Final = "xtr_session"

#: How long the step waits before it sends another code for one thing.
_RESEND_INTERVAL: Final = 60


@final
class _Served:
    """The deployment, its clock, and the end-user's browser."""

    def __init__(self, app: FastAPI, clock: MockClock, browser: httpx.AsyncClient) -> None:
        self.app = app
        self.clock = clock
        self.browser = browser

    async def claims_for(self, answered: httpx.Response) -> Mapping[str, object]:
        """Redeem the code ``answered`` sent, as the client does; return the ID token's claims."""
        transport = httpx.ASGITransport(self.app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="https://testserver") as client:
            redeemed = await client.post(
                "/token",
                data={
                    "grant_type": "authorization_code",
                    "client_id": CLIENT_ID,
                    "redirect_uri": REDIRECT_URI,
                    "code": _sent_back_with(answered)["code"],
                    "code_verifier": _VERIFIER,
                },
            )
        assert redeemed.status_code == 200, redeemed.text
        payload = cast("dict[str, str]", redeemed.json())["id_token"].split(".")[1]
        return cast(
            "Mapping[str, object]",
            json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))),
        )


def _application() -> FastAPI:
    """Return the deployment sending codes by email, its login page and code form routed."""
    app = FastAPI()
    route_the_sign_in_forms(app)
    setup(
        app,
        Kernel(
            _FIXTURE,
            env=EMAIL_PROMPT_ENV,
            # The deployment's environments include ones the kernel does not
            # name, where debug would otherwise default to off with a warning.
            debug=True,
            bundles={
                TwoFactorBundle: {"all": True},
                MailerBundle: {"all": True},
                OAuth2ServerBundle: {"all": True},
                OpenIdConnectServerBundle: {"all": True},
            },
            concurrent_scoped_access=True,
        ),
    )
    return app


@asynccontextmanager
async def _serving() -> AsyncGenerator[_Served]:
    """Serve the deployment on a clock the test moves, no email sent yet."""
    EMAILS.clear()
    clock = MockClock()
    app = _application()
    async with serving(app, {Clock: Clock(clock)}) as browser:
        yield _Served(app, clock, browser)


def _last_code() -> str:
    """Return the code the last email to ada carries."""
    events = MessageEvents()
    for event in EMAILS:
        events.add(event)
    for message in reversed(events.get_messages()):
        email = cast("Email", message)
        found = _CODE.search(str(email.get_text_body()))
        if [to.get_address() for to in email.get_to()] == [_ADDRESS] and found is not None:
            return found.group(1)
    message = f"No code was emailed to {_ADDRESS}."
    raise AssertionError(message)


def _challenge() -> str:
    digest = hashlib.sha256(_VERIFIER.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


async def _authorize(browser: httpx.AsyncClient) -> httpx.Response:
    """Ask for a code and an ID token as the client, the browser carrying whoever is signed in."""
    return await browser.get(
        "/authorize",
        params={
            "response_type": "code",
            "client_id": CLIENT_ID,
            "redirect_uri": REDIRECT_URI,
            "scope": "openid read",
            "state": "af0ifjsldkj",
            "code_challenge": _challenge(),
            "code_challenge_method": "S256",
        },
    )


def _sent_back_with(answered: httpx.Response) -> dict[str, str]:
    """Return what a redirect to the client carries back to it."""
    assert answered.status_code == 302, answered.text
    location = answered.headers["location"]
    assert location.startswith(f"{REDIRECT_URI}?"), location
    return dict(parse_qsl(urlsplit(location).query))


async def _followed(browser: httpx.AsyncClient, redirect: httpx.Response) -> httpx.Response:
    """Follow ``redirect`` once, as the browser does."""
    return await browser.get(redirect.headers["location"])


async def _enrolled(served: _Served) -> list[str]:
    """Sign ada in, enrol her address and issue her backup codes, in JSON; return the codes.

    The browser then starts a new session, as one coming back another day.
    """
    browser = served.browser
    _ = await log_in(browser)
    begun = await browser.post("/account/two-factor/email", json={"email": _ADDRESS})
    assert begun.status_code == 202, begun.text
    confirmed = await browser.post(
        "/account/two-factor/email/confirm",
        json={"code": _last_code()},
    )
    assert confirmed.status_code == 200, confirmed.text
    issued = await browser.post("/account/two-factor/backup-codes", json={})
    assert issued.status_code == 201, issued.text
    browser.cookies.delete(_SESSION_COOKIE)
    served.clock.sleep(_RESEND_INTERVAL)
    return cast("list[str]", issued.json()["codes"])


async def _held_at_the_code_form(served: _Served) -> httpx.Response:
    """Ask for an ID token, sign ada in with her password, and open the code form she is held at."""
    sent = await _authorize(served.browser)
    assert path_of(sent) == LOGIN_PATH
    held = await _followed(served.browser, await log_in(served.browser))
    assert path_of(held) == TWO_FACTOR_FORM_PATH
    form = await served.browser.get(TWO_FACTOR_FORM_PATH)
    assert form.status_code == 200, form.text
    return form


async def test_an_address_enrolled_proves_the_step_by_a_code_sent_again() -> None:
    async with _serving() as served:
        _ = await _enrolled(served)
        form = await _held_at_the_code_form(served)
        first = _last_code()
        served.clock.sleep(_RESEND_INTERVAL)
        resent = await served.browser.post("/2fa/email/resend", json={})
        again = _last_code()
        superseded = await submit_code(served.browser, first)
        finished = await submit_code(served.browser, again)
        claims = await served.claims_for(await _followed(served.browser, finished))

    assert form.json()["provider"] == "email"
    assert resent.status_code == 202, resent.text
    # Sending a code ends the one sent before for the same thing.
    assert path_of(superseded) == TWO_FACTOR_FORM_PATH
    assert path_of(finished) == "/authorize"
    assert claims["amr"] == ["mfa", "otp", "pwd"]


async def test_a_backup_code_proves_the_step_in_place_of_the_emailed_code() -> None:
    async with _serving() as served:
        codes = await _enrolled(served)
        _ = await _held_at_the_code_form(served)
        finished = await submit_code(served.browser, codes[0])
        claims = await served.claims_for(await _followed(served.browser, finished))

    assert path_of(finished) == "/authorize"
    assert claims["amr"] == ["mfa", "otp", "pwd"]
