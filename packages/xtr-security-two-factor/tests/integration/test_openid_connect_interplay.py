"""How the second step meets a client's ``prompt`` and ``max_age``, and what the ID token says.

The deployment serves the authorization endpoint with the OpenID Connect
provider listed and its prompt step in the login firewall's chain. ``ada``
enrolled a second factor. A sign-in asked for afresh — ``prompt=login``, or
one older than ``max_age`` — proves both factors again: the password form is
shown, then the code form, and a trusted browser does not skip the code. A
pending second step is abandoned on ``prompt=login``, and on ``max_age`` once
its password is older than it: finishing that old step never stands in for the
fresh sign-in the client asked for. A pending step whose password is within
``max_age`` is finished, and the endpoint weighs the sign-in again on return.

The ID token states when the end-user finished signing in (``auth_time``, the
code's moment after two steps) and how (``amr``): the methods proven within
``max_age`` when one was asked, only those proven since a fresh sign-in was
demanded on the way back from one, and ``mfa`` beside two kinds of factor or
a first factor that says it proved several.

Two cases are pinned beside the endpoint's own tests, in
``test_served_authorization_endpoint``: a pending sign-in asking for no page
(``prompt=none``) answered ``login_required``, and a trusted browser owing
the code to ``prompt=login``.
"""

from __future__ import annotations

import base64
import hashlib
import json
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Annotated, Final, cast, final
from urllib.parse import parse_qsl, urlsplit

import httpx
import pytest
from fastapi import FastAPI, Request
from xtr_clock import Clock, MockClock
from xtr_dependency_injection import Injected, Kernel
from xtr_http_kernel import setup
from xtr_http_message_contracts import ServerRequestInterface
from xtr_security_http import AuthenticationUtils, SecurityRequestAttributes
from xtr_security_oauth2_server.bundle import OAuth2ServerBundle
from xtr_security_openid_connect_server.bundle import OpenIdConnectServerBundle
from xtr_security_openid_connect_server.prompt import (
    RE_AUTHENTICATION_MAX_AGE,
    RE_AUTHENTICATION_PROMPT_LOGIN,
)

from tests.fixtures.authorization_server.config import (
    HONOURING_PROMPT_ENV,
    PASSKEY_PROMPT_ENV,
    PROMPT_ENV,
    REMEMBERED_PROMPT_ENV,
    TRUSTED_PROMPT_ENV,
)
from tests.fixtures.authorization_server.services import CLIENT_ID, REDIRECT_URI
from tests.fixtures.two_factor_firewalls.bundle import FakeProvidersBundle
from tests.support.served import (
    LOGIN_PATH,
    TWO_FACTOR_FORM_PATH,
    log_in,
    path_of,
    serving,
    submit_code,
)
from xtr_security_two_factor import TwoFactorForm, TwoFactorFormContext
from xtr_security_two_factor.bundle import TwoFactorBundle

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Mapping

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.authorization_server"

#: What a sign-in asks for: to sign the end-user in, and the deployment's scope.
_SCOPE: Final = "openid read"

#: What the client sends to tie the answer to its request.
_STATE: Final = "af0ifjsldkj"

#: A proof key within the length the standard allows.
_VERIFIER: Final = "a-code-verifier-long-enough-for-the-standard"

#: The cookie the session's ID travels in.
_SESSION_COOKIE: Final = "xtr_session"

#: How long a client lets a sign-in be in the tests asking for a short one.
_SHORT_MAX_AGE: Final = 60

#: How long a client lets a sign-in be in the tests asking for an hour.
_HOUR: Final = 3600

#: How long after a demanded sign-in the end-user makes it: proofs are whole
#: seconds, and only one made after the second of the demand counts for it.
_A_SECOND: Final = 1


@final
class _Served:
    """The deployment, its clock, and the end-user's browser."""

    def __init__(self, app: FastAPI, clock: MockClock, browser: httpx.AsyncClient) -> None:
        self.app = app
        self.clock = clock
        self.browser = browser

    def now(self) -> int:
        """Return where the clock stands, in seconds since the epoch."""
        return int(self.clock.now().timestamp())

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
        id_token = cast("dict[str, str]", redeemed.json())["id_token"]
        payload = id_token.split(".")[1]
        return cast(
            "Mapping[str, object]",
            json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))),
        )


def _with_state_bag(request: Request, served: ServerRequestInterface) -> ServerRequestInterface:
    """Return the served message carrying the state bag the firewall parked the session on."""
    state = cast("dict[str, object]", request.scope["state"])
    return served.with_attribute(SecurityRequestAttributes.STATE_BAG, state)


def _application(env: str) -> FastAPI:
    """Return the deployment built in ``env``, its login page telling what was asked afresh."""
    app = FastAPI()

    @app.get(LOGIN_PATH)
    async def login_page(
        request: Request,
        served: Injected[ServerRequestInterface],
    ) -> dict[str, object]:
        utils = AuthenticationUtils(_with_state_bag(request, served))
        return {"re_authentication": await utils.get_re_authentication_attribute()}

    @app.get(TWO_FACTOR_FORM_PATH)
    async def two_factor_form(
        form: Annotated[TwoFactorFormContext, TwoFactorForm()],
    ) -> dict[str, object]:
        return {"provider": form.provider_name}

    setup(
        app,
        Kernel(
            _FIXTURE,
            env=env,
            # The deployment's environments include ones the kernel does not
            # name, where debug would otherwise default to off with a warning.
            debug=True,
            bundles={
                TwoFactorBundle: {"all": True},
                FakeProvidersBundle: {"all": True},
                OAuth2ServerBundle: {"all": True},
                OpenIdConnectServerBundle: {"all": True},
            },
            concurrent_scoped_access=True,
        ),
    )
    return app


@asynccontextmanager
async def _serving(env: str = PROMPT_ENV) -> AsyncGenerator[_Served]:
    """Serve the deployment built in ``env`` on a clock the test moves."""
    clock = MockClock()
    app = _application(env)
    async with serving(app, {Clock: Clock(clock)}) as browser:
        yield _Served(app, clock, browser)


def _challenge() -> str:
    digest = hashlib.sha256(_VERIFIER.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


async def _authorize(browser: httpx.AsyncClient, **extra: str) -> httpx.Response:
    """Ask for a code and an ID token as the client, the browser carrying whoever is signed in."""
    return await browser.get(
        "/authorize",
        params={
            "response_type": "code",
            "client_id": CLIENT_ID,
            "redirect_uri": REDIRECT_URI,
            "scope": _SCOPE,
            "state": _STATE,
            "code_challenge": _challenge(),
            "code_challenge_method": "S256",
            **extra,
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


async def _asked_afresh_for(browser: httpx.AsyncClient) -> object:
    """Return what the login page says the sign-in afresh was asked for."""
    page = await browser.get(LOGIN_PATH)
    assert page.status_code == 200, page.text
    return cast("dict[str, object]", page.json())["re_authentication"]


async def _signed_in(served: _Served) -> None:
    """Sign ada in with both factors through the endpoint, and spend the code it is given."""
    _ = await log_in(served.browser)
    _ = await _authorize(served.browser)
    finished = await submit_code(served.browser)
    _ = await served.claims_for(await _followed(served.browser, finished))


async def test_nobody_proves_both_factors_and_the_id_token_states_both() -> None:
    async with _serving() as served:
        sent = await _authorize(served.browser)
        logged_in = await log_in(served.browser)
        held = await _followed(served.browser, logged_in)
        served.clock.sleep(_SHORT_MAX_AGE)
        finished = await submit_code(served.browser)
        finished_at = served.now()
        claims = await served.claims_for(await _followed(served.browser, finished))

    assert path_of(sent) == LOGIN_PATH
    assert path_of(logged_in) == "/authorize"
    assert path_of(held) == TWO_FACTOR_FORM_PATH
    assert path_of(finished) == "/authorize"
    assert claims["auth_time"] == finished_at
    assert claims["amr"] == ["mfa", "otp", "pwd"]


async def test_a_pending_sign_in_within_max_age_finishes_its_step_and_is_given_a_code() -> None:
    async with _serving() as served:
        _ = await log_in(served.browser)
        served.clock.sleep(_SHORT_MAX_AGE / 3)
        held = await _authorize(served.browser, max_age=str(_SHORT_MAX_AGE))
        served.clock.sleep(_SHORT_MAX_AGE / 3)
        finished = await submit_code(served.browser)
        finished_at = served.now()
        claims = await served.claims_for(await _followed(served.browser, finished))

    assert path_of(held) == TWO_FACTOR_FORM_PATH
    assert path_of(finished) == "/authorize"
    assert claims["auth_time"] == finished_at
    assert claims["amr"] == ["mfa", "otp", "pwd"]


async def test_a_pending_sign_in_older_than_max_age_proves_the_password_again() -> None:
    async with _serving() as served:
        _ = await log_in(served.browser)
        served.clock.sleep(2 * _SHORT_MAX_AGE)
        sent = await _authorize(served.browser, max_age=str(_SHORT_MAX_AGE))
        asked = await _asked_afresh_for(served.browser)
        old_step = await submit_code(served.browser)
        after_old_step = await _authorize(served.browser, max_age=str(_SHORT_MAX_AGE))
        served.clock.sleep(_A_SECOND)
        logged_in = await log_in(served.browser)
        held = await _followed(served.browser, logged_in)
        finished = await submit_code(served.browser)
        finished_at = served.now()
        claims = await served.claims_for(await _followed(served.browser, finished))

    assert path_of(sent) == LOGIN_PATH
    assert asked == RE_AUTHENTICATION_MAX_AGE
    # The old step's code is refused — no pending sign-in is left to finish —
    # and the endpoint still finds nobody signed in.
    assert path_of(old_step) == TWO_FACTOR_FORM_PATH
    assert path_of(after_old_step) == LOGIN_PATH
    assert path_of(held) == TWO_FACTOR_FORM_PATH
    assert claims["auth_time"] == finished_at
    assert claims["amr"] == ["mfa", "otp", "pwd"]


async def test_a_pending_sign_in_asked_to_sign_in_afresh_proves_both_factors_again() -> None:
    async with _serving() as served:
        _ = await log_in(served.browser)
        served.clock.sleep(_SHORT_MAX_AGE)
        sent = await _authorize(served.browser, prompt="login")
        asked = await _asked_afresh_for(served.browser)
        old_step = await submit_code(served.browser)
        after_old_step = await _authorize(served.browser)
        served.clock.sleep(_A_SECOND)
        logged_in = await log_in(served.browser)
        held = await _followed(served.browser, logged_in)
        served.clock.sleep(_SHORT_MAX_AGE)
        finished = await submit_code(served.browser)
        finished_at = served.now()
        claims = await served.claims_for(await _followed(served.browser, finished))

    assert path_of(sent) == LOGIN_PATH
    assert asked == RE_AUTHENTICATION_PROMPT_LOGIN
    assert path_of(old_step) == TWO_FACTOR_FORM_PATH
    assert path_of(after_old_step) == LOGIN_PATH
    # The request waits to be answered without ``login``, or the return trip
    # would ask again.
    assert "prompt" not in dict(parse_qsl(urlsplit(logged_in.headers["location"]).query))
    assert path_of(held) == TWO_FACTOR_FORM_PATH
    assert claims["auth_time"] == finished_at
    assert claims["amr"] == ["mfa", "otp", "pwd"]


async def test_a_signed_in_end_user_asked_to_sign_in_afresh_proves_both_factors_again() -> None:
    async with _serving() as served:
        await _signed_in(served)
        served.clock.sleep(_SHORT_MAX_AGE)
        sent = await _authorize(served.browser, prompt="login")
        asked = await _asked_afresh_for(served.browser)
        served.clock.sleep(_A_SECOND)
        logged_in = await log_in(served.browser)
        held = await _followed(served.browser, logged_in)
        served.clock.sleep(_SHORT_MAX_AGE)
        finished = await submit_code(served.browser)
        finished_at = served.now()
        claims = await served.claims_for(await _followed(served.browser, finished))

    assert path_of(sent) == LOGIN_PATH
    assert asked == RE_AUTHENTICATION_PROMPT_LOGIN
    assert path_of(held) == TWO_FACTOR_FORM_PATH
    assert claims["auth_time"] == finished_at
    assert claims["amr"] == ["mfa", "otp", "pwd"]


async def test_a_sign_in_older_than_max_age_proves_both_factors_again() -> None:
    async with _serving() as served:
        await _signed_in(served)
        served.clock.sleep(3 * _HOUR)
        sent = await _authorize(served.browser, max_age=str(_HOUR))
        asked = await _asked_afresh_for(served.browser)
        code_alone = await submit_code(served.browser)
        after_code_alone = await _authorize(served.browser, max_age=str(_HOUR))
        served.clock.sleep(_A_SECOND)
        logged_in = await log_in(served.browser)
        held = await _followed(served.browser, logged_in)
        finished = await submit_code(served.browser)
        finished_at = served.now()
        claims = await served.claims_for(await _followed(served.browser, finished))

    assert path_of(sent) == LOGIN_PATH
    assert asked == RE_AUTHENTICATION_MAX_AGE
    # A code with no fresh password before it starts no sign-in of its own.
    assert path_of(code_alone) == TWO_FACTOR_FORM_PATH
    assert path_of(after_code_alone) == LOGIN_PATH
    assert path_of(held) == TWO_FACTOR_FORM_PATH
    assert claims["auth_time"] == finished_at
    assert claims["amr"] == ["mfa", "otp", "pwd"]


async def _trusted(served: _Served) -> None:
    """Sign ada in through the endpoint, trusting the browser, then start a new browser session."""
    _ = await log_in(served.browser)
    _ = await _authorize(served.browser)
    finished = await submit_code(served.browser, trusted=True)
    _ = await served.claims_for(await _followed(served.browser, finished))
    served.browser.cookies.delete(_SESSION_COOKIE)


async def test_a_trusted_browser_signed_in_longer_ago_than_max_age_owes_the_code_again() -> None:
    async with _serving(TRUSTED_PROMPT_ENV) as served:
        await _trusted(served)
        _ = await log_in(served.browser)
        served.clock.sleep(3 * _HOUR)
        sent = await _authorize(served.browser, max_age=str(_HOUR))
        asked = await _asked_afresh_for(served.browser)
        served.clock.sleep(_A_SECOND)
        logged_in = await log_in(served.browser)
        held = await _followed(served.browser, logged_in)

    assert path_of(sent) == LOGIN_PATH
    assert asked == RE_AUTHENTICATION_MAX_AGE
    assert path_of(held) == TWO_FACTOR_FORM_PATH


async def test_a_code_proven_longer_ago_than_max_age_is_no_method_of_the_sign_in() -> None:
    # Where a trusted browser skips the step of a sign-in asked for afresh, the
    # password is proven anew while the code's proof is the one of hours ago.
    async with _serving(HONOURING_PROMPT_ENV) as served:
        _ = await log_in(served.browser)
        _ = await _authorize(served.browser)
        finished = await submit_code(served.browser, trusted=True)
        _ = await served.claims_for(await _followed(served.browser, finished))
        served.clock.sleep(3 * _HOUR)
        _ = await _authorize(served.browser, max_age=str(_HOUR))
        served.clock.sleep(_A_SECOND)
        logged_in = await log_in(served.browser)
        logged_in_at = served.now()
        claims = await served.claims_for(await _followed(served.browser, logged_in))

    assert claims["auth_time"] == logged_in_at
    assert claims["amr"] == ["pwd"]


async def test_a_trusted_browser_honoured_on_prompt_login_states_the_password_alone() -> None:
    # The code proven at the first sign-in is carried over to the token of the
    # one prompt=login demanded, which the trusted browser let skip the step:
    # no part of it, and no second factor to make the password ``mfa``.
    async with _serving(HONOURING_PROMPT_ENV) as served:
        _ = await log_in(served.browser)
        _ = await _authorize(served.browser)
        finished = await submit_code(served.browser, trusted=True)
        _ = await served.claims_for(await _followed(served.browser, finished))
        served.clock.sleep(_HOUR)
        _ = await _authorize(served.browser, prompt="login")
        served.clock.sleep(_A_SECOND)
        logged_in = await log_in(served.browser)
        logged_in_at = served.now()
        claims = await served.claims_for(await _followed(served.browser, logged_in))

    assert claims["auth_time"] == logged_in_at
    assert claims["amr"] == ["pwd"]


async def test_a_remembered_browser_is_no_finished_sign_in_at_the_endpoint() -> None:
    async with _serving(REMEMBERED_PROMPT_ENV) as served:
        _ = await log_in(served.browser, remember=True)
        _ = await submit_code(served.browser)
        served.browser.cookies.delete(_SESSION_COOKIE)

        sent = await _authorize(served.browser)

    assert path_of(sent) == LOGIN_PATH


async def test_a_remembered_browser_asked_for_max_age_proves_both_factors() -> None:
    async with _serving(REMEMBERED_PROMPT_ENV) as served:
        _ = await log_in(served.browser, remember=True)
        _ = await submit_code(served.browser)
        served.browser.cookies.delete(_SESSION_COOKIE)

        sent = await _authorize(served.browser, max_age=str(_HOUR))
        asked = await _asked_afresh_for(served.browser)
        served.clock.sleep(_A_SECOND)
        logged_in = await log_in(served.browser)
        held = await _followed(served.browser, logged_in)

    assert path_of(sent) == LOGIN_PATH
    assert asked == RE_AUTHENTICATION_MAX_AGE
    assert path_of(held) == TWO_FACTOR_FORM_PATH


async def test_a_trusted_browser_signing_in_later_states_the_password_alone() -> None:
    async with _serving(TRUSTED_PROMPT_ENV) as served:
        await _trusted(served)
        served.clock.sleep(_HOUR)
        _ = await _authorize(served.browser)
        logged_in = await log_in(served.browser)
        logged_in_at = served.now()
        claims = await served.claims_for(await _followed(served.browser, logged_in))

    assert claims["auth_time"] == logged_in_at
    assert claims["amr"] == ["pwd"]


async def test_a_first_factor_proving_several_starts_no_step_and_says_so() -> None:
    async with _serving(PASSKEY_PROMPT_ENV) as served:
        _ = await _authorize(served.browser)
        logged_in = await log_in(served.browser)
        logged_in_at = served.now()
        claims = await served.claims_for(await _followed(served.browser, logged_in))

    assert claims["auth_time"] == logged_in_at
    assert claims["amr"] == ["hwk", "mfa", "user"]
