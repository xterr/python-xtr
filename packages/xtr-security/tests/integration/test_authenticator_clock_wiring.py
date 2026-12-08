"""The clock the authenticators read the time on, built over the application's services.

Boots the fixtures with the application's clock frozen — a firewall remembering
its logins and following login links, the same remembered logins kept in
series, and an OIDC login asserting its client with a signed JWT — and reads
back what every service reading the time was built with: the application's
clock, the one a test freezes, never the system clock beside it.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Final, cast

import pytest
from xtr_clock import Clock, MockClock
from xtr_dependency_injection import Kernel, unit_of_work
from xtr_dependency_injection.testing import boot_for_test
from xtr_http_client import MockHttpClient
from xtr_http_client.response import MockResponse
from xtr_http_client_contracts import HttpClientInterface
from xtr_security_http import (
    LoginLinkHandler,
    PersistentRememberMeHandler,
    SignatureRememberMeHandler,
)
from xtr_security_http.authenticator.oidc_login_authenticator import OidcLoginAuthenticator
from xtr_security_http.oauth2.client_authentication.client_secret_jwt import ClientSecretJwt
from xtr_security_http.oidc import (
    OidcClient,
    OidcIdToken,
    OidcLogoutToken,
    OidcSignatureVerifier,
    OidcTokenRefresher,
)

from tests.fixtures.scoped_provider_app.bundles import BUNDLES as SCOPED_PROVIDER_BUNDLES
from tests.fixtures.scoped_provider_app.config import PERSISTENT_ENV
from tests.fixtures.stateful_app.config import ASSERTING_ENV
from xtr_security.bundle import SecurityBundle
from xtr_security.factory.login_link_factory import login_link_handler_name
from xtr_security.factory.remember_me_factory import remember_me_handler_name

if TYPE_CHECKING:
    from collections.abc import Hashable

    from xtr_http_client_contracts import RequestOptions

pytestmark = pytest.mark.anyio

#: Where the application's clock is frozen.
_NOW: Final = datetime(2026, 12, 8, 9, 0, tzinfo=UTC)

#: The provider's discovery document: the issuer a client assertion is addressed to.
_DOCUMENT: Final = {
    "issuer": "https://issuer.example",
    "authorization_endpoint": "https://issuer.example/authorize",
    "token_endpoint": "https://issuer.example/token",
    "jwks_uri": "https://issuer.example/jwks",
}


def _remember_me_kernel() -> Kernel:
    """Return the kernel of the fixture remembering its logins and following login links."""
    return Kernel(
        "tests.fixtures.remember_me_app",
        env="test",
        bundles={SecurityBundle: {"all": True}},
    )


def _discovery(method: str, url: str, options: RequestOptions) -> MockResponse:
    """Answer every fetch of the provider with its discovery document."""
    del method, url, options
    return MockResponse(
        json.dumps(_DOCUMENT).encode(),
        {"http_code": 200, "response_headers": {"Content-Type": "application/json"}},
    )


async def test_a_remembered_login_is_signed_on_the_applications_clock() -> None:
    frozen = Clock(MockClock(_NOW))

    async with (
        await boot_for_test(_remember_me_kernel(), overrides={Clock: frozen}) as booted,
        unit_of_work(booted.container) as unit,
    ):
        handler = await unit.get(SignatureRememberMeHandler, remember_me_handler_name("main"))

    assert handler._clock is frozen
    assert handler._signature_hasher._clock is frozen


async def test_a_login_link_is_minted_and_checked_on_the_applications_clock() -> None:
    frozen = Clock(MockClock(_NOW))

    async with (
        await boot_for_test(_remember_me_kernel(), overrides={Clock: frozen}) as booted,
        unit_of_work(booted.container) as unit,
    ):
        handler = await unit.get(LoginLinkHandler, login_link_handler_name("main"))

    assert handler._clock is frozen
    assert handler._signature_hasher._clock is frozen


async def test_remembered_logins_kept_in_series_are_dated_on_the_applications_clock() -> None:
    frozen = Clock(MockClock(_NOW))
    kernel = Kernel(
        "tests.fixtures.scoped_provider_app",
        env=PERSISTENT_ENV,
        debug=True,
        bundles=SCOPED_PROVIDER_BUNDLES,
    )

    async with (
        await boot_for_test(kernel, env=PERSISTENT_ENV, overrides={Clock: frozen}) as booted,
        unit_of_work(booted.container) as unit,
    ):
        handler = await unit.get(PersistentRememberMeHandler, remember_me_handler_name("main"))

    assert handler._clock is frozen


async def test_every_service_of_an_oidc_login_reads_the_applications_clock() -> None:
    frozen = Clock(MockClock(_NOW))
    kernel = Kernel(
        "tests.fixtures.stateful_app",
        env=ASSERTING_ENV,
        debug=True,
        bundles={SecurityBundle: {"all": True}},
    )
    overrides: dict[type | tuple[type, Hashable], object] = {
        Clock: frozen,
        (HttpClientInterface, "main#oidc_http_client"): MockHttpClient(_discovery),
    }

    async with (
        await boot_for_test(kernel, env=ASSERTING_ENV, overrides=overrides) as booted,
        unit_of_work(booted.container) as unit,
    ):
        authenticator = await unit.get(OidcLoginAuthenticator, "main")
        client = await unit.get(OidcClient, "main#oidc_client")
        id_token = await unit.get(OidcIdToken, "main#oidc_id_token")
        verifier = await unit.get(OidcSignatureVerifier, "main#oidc_signature_verifier")
        refresher = await unit.get(OidcTokenRefresher, "main#oidc_token_refresher")
        logout_token = await unit.get(OidcLogoutToken, "main#oidc_logout_token")

    assert authenticator._clock is frozen
    assert cast("ClientSecretJwt", client._client_authentication)._clock is frozen
    assert id_token._clock is frozen
    assert verifier._clock is frozen
    assert refresher._clock is frozen
    assert logout_token._clock is frozen
