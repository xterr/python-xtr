"""The authorization endpoint never answers a sign-in whose second step is pending.

The end-user's browser reaches ``/authorize`` with the password proven and the
code still owed. The firewall's second step holds the pending sign-in to its
own paths: the browser is sent to the code form, and comes back to the endpoint
once the code finished the sign-in — only then is a code issued to the client.
With the OpenID Connect provider listed, a request forbidding any page
(``prompt=none``) is answered ``login_required`` instead, as for nobody signed
in; one demanding a fresh sign-in (``prompt=login``) owes the code again, even
from a browser the user trusted.

The endpoint's access rule changes none of it. The deployment here asks for a
finished sign-in; the one environment asking only for someone signed in — which
a pending sign-in is — holds the browser back all the same: the second step
lets a pending sign-in reach only the paths open to anyone or to the step itself.
"""

from __future__ import annotations

import base64
import hashlib
from typing import TYPE_CHECKING, Final
from urllib.parse import parse_qsl, urlsplit

import pytest
from fastapi import FastAPI
from xtr_clock import Clock, MockClock
from xtr_dependency_injection import Kernel
from xtr_http_kernel import setup
from xtr_security_oauth2_server.bundle import OAuth2ServerBundle
from xtr_security_openid_connect_server.bundle import OpenIdConnectServerBundle

from tests.fixtures.authorization_server.config import (
    OPEN_TO_ANYONE_ENV,
    PROMPT_ENV,
    SIGNED_IN_ONLY_ENV,
    TRUSTED_PROMPT_ENV,
)
from tests.fixtures.authorization_server.services import CLIENT_ID, REDIRECT_URI
from tests.fixtures.two_factor_firewalls.bundle import FakeProvidersBundle
from tests.support.served import (
    TWO_FACTOR_FORM_PATH,
    log_in,
    path_of,
    route_the_sign_in_forms,
    serving,
    submit_code,
)
from xtr_security_two_factor.bundle import TwoFactorBundle

if TYPE_CHECKING:
    from collections.abc import Mapping

    import httpx
    from xtr_dependency_injection.bundle.bundle import AnyBundle

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.authorization_server"

#: What the client sends to tie the answer to its request.
_STATE: Final = "af0ifjsldkj"

#: A proof key within the length the standard allows.
_VERIFIER: Final = "a-code-verifier-long-enough-for-the-standard"

#: The endpoint served under either rule it is given: a finished sign-in, the
#: one a deployment with a second step asks, or only someone signed in, the one
#: an authorization server alone is usually given.
_UNDER_EITHER_RULE: Final = pytest.mark.parametrize(
    "env",
    ["test", SIGNED_IN_ONLY_ENV],
    ids=["finished-sign-in", "someone-signed-in"],
)


def _served(env: str = "test", *, openid: bool = False) -> FastAPI:
    """Return the deployment built in ``env``, with the OpenID Connect provider when asked."""
    bundles: dict[type[AnyBundle], Mapping[str, bool]] = {
        TwoFactorBundle: {"all": True},
        FakeProvidersBundle: {"all": True},
        OAuth2ServerBundle: {"all": True},
    }
    if openid:
        bundles[OpenIdConnectServerBundle] = {"all": True}
    app = FastAPI()
    route_the_sign_in_forms(app)
    setup(
        app,
        Kernel(
            _FIXTURE,
            env=env,
            # The deployment's environments include ones the kernel does not
            # name, where debug would otherwise default to off with a warning.
            debug=True,
            bundles=bundles,
            concurrent_scoped_access=True,
        ),
    )
    return app


def _challenge() -> str:
    digest = hashlib.sha256(_VERIFIER.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


async def _authorize(
    client: httpx.AsyncClient,
    scope: str = "read",
    **extra: str,
) -> httpx.Response:
    """Ask for a code as the client, the browser carrying whoever is signed in."""
    return await client.get(
        "/authorize",
        params={
            "response_type": "code",
            "client_id": CLIENT_ID,
            "redirect_uri": REDIRECT_URI,
            "scope": scope,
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


@_UNDER_EITHER_RULE
async def test_a_pending_sign_in_is_sent_to_the_code_form_and_given_no_code(env: str) -> None:
    async with serving(_served(env)) as client:
        _ = await log_in(client)

        answered = await _authorize(client)

    assert path_of(answered) == TWO_FACTOR_FORM_PATH
    assert "code=" not in answered.headers["location"]


async def test_an_endpoint_open_to_anyone_still_gives_a_pending_sign_in_no_code() -> None:
    # The second step lets a pending sign-in through a path open to anyone;
    # the endpoint itself refuses a sign-in that has not finished.
    async with serving(_served(OPEN_TO_ANYONE_ENV)) as client:
        _ = await log_in(client)

        answered = await _authorize(client)

    sent = _sent_back_with(answered)
    assert sent["error"] == "access_denied"
    assert "code" not in sent


@_UNDER_EITHER_RULE
async def test_the_finished_sign_in_returns_to_the_endpoint_and_is_given_a_code(env: str) -> None:
    async with serving(_served(env)) as client:
        _ = await log_in(client)
        _ = await _authorize(client)

        finished = await submit_code(client)
        answered = await client.get(finished.headers["location"])

    assert path_of(finished) == "/authorize"
    sent = _sent_back_with(answered)
    assert sent["state"] == _STATE
    assert "code" in sent


async def _trust_the_browser(client: httpx.AsyncClient) -> None:
    """Sign ada in through the endpoint, finishing her step asking to trust the browser."""
    _ = await log_in(client)
    _ = await _authorize(client, "openid read")
    finished = await submit_code(client, trusted=True)
    assert any(
        header.startswith("__Host-two_factor_trusted=")
        for header in finished.headers.get_list("set-cookie")
    )


async def test_a_trusted_browser_signing_in_again_is_given_a_code_on_its_password() -> None:
    async with serving(_served(TRUSTED_PROMPT_ENV, openid=True)) as client:
        await _trust_the_browser(client)
        _ = await log_in(client)

        answered = await _authorize(client, "openid read")

    assert "code" in _sent_back_with(answered)


async def test_a_sign_in_demanded_afresh_owes_the_code_though_the_browser_is_trusted() -> None:
    # Proofs are whole seconds, and only one made after the second of the
    # demand answers it: the clock is moved on before the password is typed.
    clock = MockClock()
    async with serving(_served(TRUSTED_PROMPT_ENV, openid=True), {Clock: Clock(clock)}) as client:
        await _trust_the_browser(client)
        sent_to_login = await _authorize(client, "openid read", prompt="login")
        clock.sleep(1)
        _ = await log_in(client)

        answered = await _authorize(client, "openid read")

    assert path_of(sent_to_login) == "/login"
    assert path_of(answered) == TWO_FACTOR_FORM_PATH


async def test_a_pending_sign_in_asking_for_an_id_token_is_sent_to_the_code_form() -> None:
    async with serving(_served(PROMPT_ENV, openid=True)) as client:
        _ = await log_in(client)

        answered = await _authorize(client, "openid read")

    assert path_of(answered) == TWO_FACTOR_FORM_PATH


async def test_a_pending_sign_in_forbidding_any_page_is_answered_login_required() -> None:
    async with serving(_served(PROMPT_ENV, openid=True)) as client:
        _ = await log_in(client)

        answered = await _authorize(client, "openid read", prompt="none")

    sent = _sent_back_with(answered)
    assert sent["error"] == "login_required"
    assert "code" not in sent


async def test_the_finished_sign_in_is_given_its_code_by_the_provider() -> None:
    async with serving(_served(PROMPT_ENV, openid=True)) as client:
        _ = await log_in(client)
        _ = await _authorize(client, "openid read")

        finished = await submit_code(client)
        answered = await client.get(finished.headers["location"])

    sent = _sent_back_with(answered)
    assert sent["state"] == _STATE
    assert "code" in sent
