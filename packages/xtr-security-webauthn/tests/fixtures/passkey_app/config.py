"""A firewall signing users in with a passkey, and passkeys kept in this process.

Each environment beside ``test`` changes one thing of it, named by its constant.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from xtr_dependency_injection import configure, when
from xtr_security.bundle import (
    AccessControlConfig,
    FirewallConfig,
    InMemoryUserProviderConfig,
    LogoutConfig,
    SecurityConfig,
)

from tests.fixtures.passkey_app.anchors import AUTHORITY
from tests.fixtures.passkey_app.services import ScopedRefusal, ScopedSignInAnswer
from xtr_security_webauthn.bundle import (
    InMemoryPersistenceConfig,
    OptionsThrottlingConfig,
    WebauthnAuthenticatorConfig,
    WebauthnConfig,
)

__all__ = [
    "KEPT_SESSION_ENV",
    "SCOPED_ANSWERS_ENV",
    "STAFF_CHECK",
    "STAFF_OPTIONS",
    "THROTTLED_ENV",
    "TRUSTED_ENV",
    "TWO_FIREWALLS_ENV",
    "answering_through_services_of_each_request",
    "beside_a_staff_firewall",
    "counting_two_options",
    "keeping_the_session_at_a_sign_out",
    "security",
    "trusting_the_test_authority",
    "webauthn",
]

THROTTLED_ENV: Final = "throttled"
"""Each client may ask for options twice a minute."""

TWO_FIREWALLS_ENV: Final = "two_firewalls"
"""A second firewall, ``staff``, signs users in with a passkey under ``/staff``."""

KEPT_SESSION_ENV: Final = "kept_session"
"""A sign-out keeps the session, and asks no forgery token."""

TRUSTED_ENV: Final = "trusted"
"""Attestations under the test authority's root are trusted."""

SCOPED_ANSWERS_ENV: Final = "scoped_answers"
"""A sign-in and its refusal are answered by services of the request."""

STAFF_OPTIONS: Final = "/staff/passkey/options"
"""Where the ``staff`` firewall answers the options of a sign-in."""

STAFF_CHECK: Final = "/staff/passkey/check"
"""Where it checks the browser's answer to them."""

_SECRET: Final = "a-throttling-secret-long-enough-0123456789"


def _counted(limit: int = 60) -> OptionsThrottlingConfig:
    return OptionsThrottlingConfig(secret=_SECRET, limit=limit)


@configure
def security() -> SecurityConfig:
    """Sign users in with a passkey on a firewall keeping a session."""
    return SecurityConfig(
        providers={
            "users": InMemoryUserProviderConfig(
                users={"ada": {"password": None, "roles": ["ROLE_USER"]}}
            )
        },
        access_control=(
            AccessControlConfig(path=r"^/account/passkeys", attribute="IS_AUTHENTICATED_FULLY"),
            AccessControlConfig(path=r"^/me", attribute="IS_AUTHENTICATED_FULLY"),
            AccessControlConfig(path=r"^/verified", attribute="IS_USER_VERIFIED"),
        ),
        firewalls={
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=False,
                provider="users",
                logout=LogoutConfig(),
                authenticators=(WebauthnAuthenticatorConfig(options_throttling=_counted()),),
            ),
        },
    )


@configure
def webauthn() -> WebauthnConfig:
    """Keep passkeys in this process, for the test relying party."""
    return WebauthnConfig(
        rp_id="testserver",
        persistence=InMemoryPersistenceConfig(),
        fake_credentials_secret="a-decoy-secret-long-enough-for-an-hmac-key-0123",
    )


def _with_main(config: SecurityConfig, **changes: object) -> SecurityConfig:
    main = replace(config.firewalls["main"], **changes)
    return replace(config, firewalls={**config.firewalls, "main": main})


@configure
@when(THROTTLED_ENV)
def counting_two_options(config: SecurityConfig) -> SecurityConfig:
    """Let each client ask for options twice a minute, a sign-in's and a registration's alike."""
    return _with_main(
        config, authenticators=(WebauthnAuthenticatorConfig(options_throttling=_counted(2)),)
    )


@configure
@when(TWO_FIREWALLS_ENV)
def beside_a_staff_firewall(config: SecurityConfig) -> SecurityConfig:
    """Sign users in with a passkey on a ``staff`` firewall too, matched first."""
    staff = FirewallConfig(
        pattern=r"^/staff",
        stateless=False,
        provider="users",
        authenticators=(
            WebauthnAuthenticatorConfig(
                options_path=STAFF_OPTIONS, check_path=STAFF_CHECK, options_throttling=_counted()
            ),
        ),
    )
    return replace(config, firewalls={"staff": staff, **config.firewalls})


@configure
@when(KEPT_SESSION_ENV)
def keeping_the_session_at_a_sign_out(config: SecurityConfig) -> SecurityConfig:
    """Sign out without ending the session, and without a forgery token."""
    return _with_main(config, logout=LogoutConfig(enable_csrf=False, invalidate_session=False))


@configure
@when(SCOPED_ANSWERS_ENV)
def answering_through_services_of_each_request(config: SecurityConfig) -> SecurityConfig:
    """Answer a sign-in and a refusal through the fixture's scoped answers."""
    return _with_main(
        config,
        authenticators=(
            WebauthnAuthenticatorConfig(
                options_throttling=_counted(),
                success_answer=ScopedSignInAnswer,
                failure_answer=ScopedRefusal,
            ),
        ),
    )


@configure
@when(TRUSTED_ENV)
def trusting_the_test_authority(config: WebauthnConfig) -> WebauthnConfig:
    """Trust an attestation whose certificate the test authority issued."""
    return replace(config, trust_anchors=(AUTHORITY.root,))
