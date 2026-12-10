"""The factory that builds a firewall's passkey sign-in from configuration."""

from __future__ import annotations

from typing import Final

import pytest
from xtr_dependency_injection import Kernel

from tests.fixtures.refused_passkeys.config import (
    LISTED_TWICE_ENV,
    NO_ORM_ENV,
    SHARED_SECRET_ENV,
    STATELESS_CACHED_ENV,
    STATELESS_ENV,
    UNCOUNTED_ENV,
    UNTHROTTLED_ENV,
)
from xtr_security_webauthn.bundle import WebauthnAuthenticatorConfig, WebauthnBundle
from xtr_security_webauthn.exception import InvalidConfigurationError
from xtr_security_webauthn.factory import WebauthnAuthenticatorFactory

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.refused_passkeys"


async def _boot(env: str) -> None:
    kernel = Kernel(_FIXTURE, env=env, debug=True, bundles={WebauthnBundle: {"all": True}})
    async with await kernel.boot():
        pass


def test_it_opens_the_key_webauthn_for_its_configuration() -> None:
    factory = WebauthnAuthenticatorFactory()

    assert (factory.key, factory.priority, factory.config_type) == (
        "webauthn",
        0,
        WebauthnAuthenticatorConfig,
    )


def test_a_login_page_makes_it_a_real_entry_point_and_none_a_fallback() -> None:
    factory = WebauthnAuthenticatorFactory()

    assert factory.entry_point_kind(WebauthnAuthenticatorConfig(login_path="/login")) == "real"
    assert factory.entry_point_kind(WebauthnAuthenticatorConfig()) == "fallback"


@pytest.mark.parametrize("env", ["test", UNTHROTTLED_ENV, STATELESS_CACHED_ENV])
async def test_a_firewall_passkeys_can_serve_builds(env: str) -> None:
    await _boot(env)


@pytest.mark.parametrize(
    ("env", "named"),
    [
        (LISTED_TWICE_ENV, "lists 2 WebauthnAuthenticatorConfig"),
        (SHARED_SECRET_ENV, "options_throttling.secret"),
        (STATELESS_ENV, "stateless"),
        (UNCOUNTED_ENV, "options_throttling"),
        (NO_ORM_ENV, "orm bundle"),
    ],
)
async def test_a_firewall_passkeys_cannot_serve_is_refused_naming_why(env: str, named: str) -> None:
    with pytest.raises(InvalidConfigurationError, match=named):
        await _boot(env)
