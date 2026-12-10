"""Two firewalls on one realm: ``main`` asks a code of those who enrolled one, ``other`` never.

Both sign users in with a form or a passkey. Each environment beside ``test``
changes one thing of the second step, named by its constant.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from xtr_dependency_injection import configure, when
from xtr_security.bundle import (
    AccessControlConfig,
    FirewallConfig,
    FormLoginConfig,
    InMemoryUserProviderConfig,
    PlaintextHasherConfig,
    SecurityConfig,
)
from xtr_security_core import InMemoryUser
from xtr_security_two_factor.bundle import (
    EmailConfig,
    EnrollmentConfig,
    InMemoryPersistenceConfig,
    TotpConfig,
    TwoFactorAuthenticatorConfig,
    TwoFactorConfig,
    TwoFactorThrottlingConfig,
)

from tests.support.second_factors import KEY
from xtr_security_webauthn.bundle import InMemoryPersistenceConfig as PasskeysInMemory
from xtr_security_webauthn.bundle import WebauthnAuthenticatorConfig, WebauthnConfig

__all__ = [
    "NOTIFIED_ENV",
    "OTHER",
    "OTHER_SERVES_PASSKEYS_ENV",
    "PASSWORD",
    "WHITELISTED_ENV",
    "mailing_codes_and_notices",
    "security",
    "serving_passkeys_where_no_step_runs",
    "skipping_the_step_from_the_test_client",
    "two_factor",
    "webauthn",
]

PASSWORD: Final = "a-password"
"""Ada's password."""

OTHER: Final = "/other"
"""Where the firewall running no second step serves."""

WHITELISTED_ENV: Final = "whitelisted"
"""A sign-in from the test client's address skips its second step."""

NOTIFIED_ENV: Final = "notified"
"""Codes are sent by email too, and every change of a factor is mailed to the user's address."""

OTHER_SERVES_PASSKEYS_ENV: Final = "other_serves_passkeys"
"""The passkey routes are served by ``other``, the firewall running no step, in the same realm."""


@configure
def security() -> SecurityConfig:
    """Sign users in with a form or a passkey on both firewalls; ask a code on ``main``."""
    return SecurityConfig(
        providers={
            "users": InMemoryUserProviderConfig(
                users={"ada": {"password": PASSWORD, "roles": ["ROLE_USER"]}}
            )
        },
        # The clear-storage hasher is for tests only.
        password_hashers={InMemoryUser: PlaintextHasherConfig()},
        access_control=(
            AccessControlConfig(path=r"^/2fa", attribute="IS_AUTHENTICATED_2FA_IN_PROGRESS"),
            AccessControlConfig(path=r"^/verified", attribute="IS_USER_VERIFIED"),
            AccessControlConfig(path=r"^(/other)?/account", attribute="IS_AUTHENTICATED_FULLY"),
        ),
        firewalls={
            "other": FirewallConfig(
                pattern=rf"^{OTHER}",
                stateless=False,
                provider="users",
                authenticators=(
                    FormLoginConfig(login_path=f"{OTHER}/login", check_path=f"{OTHER}/login_check"),
                    WebauthnAuthenticatorConfig(
                        options_path=f"{OTHER}/login/passkey/options",
                        check_path=f"{OTHER}/login/passkey/check",
                        options_throttling=None,
                    ),
                ),
            ),
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=False,
                provider="users",
                authenticators=(
                    FormLoginConfig(login_path="/login", check_path="/login_check"),
                    WebauthnAuthenticatorConfig(options_throttling=None),
                    TwoFactorAuthenticatorConfig(
                        json=True,
                        throttling=TwoFactorThrottlingConfig(
                            secret="a-code-count-secret-long-enough-0123456789"
                        ),
                    ),
                ),
            ),
        },
    )


@configure
def two_factor() -> TwoFactorConfig:
    """Offer an authenticator app and its enrolment routes, a recent second factor asked of them."""
    return TwoFactorConfig(
        persistence=InMemoryPersistenceConfig(),
        recency_requires_second_factor=True,
        totp=TotpConfig(enabled=True),
        enrollment=EnrollmentConfig(enabled=True),
        encryption_keys=(KEY,),
    )


@configure
def webauthn() -> WebauthnConfig:
    """Keep passkeys in this process, for the test relying party, in the step's realm."""
    return WebauthnConfig(
        rp_id="testserver",
        persistence=PasskeysInMemory(),
        fake_credentials_secret="a-decoy-secret-long-enough-for-an-hmac-key-0123",
    )


@configure
@when(WHITELISTED_ENV)
def skipping_the_step_from_the_test_client(config: TwoFactorConfig) -> TwoFactorConfig:
    """Let a sign-in from the address the test client connects from skip its second step."""
    return replace(config, ip_whitelist=("127.0.0.1",))


@configure
@when(NOTIFIED_ENV)
def mailing_codes_and_notices(config: TwoFactorConfig) -> TwoFactorConfig:
    """Send codes by email, and mail every change of a factor to the user's confirmed address."""
    return replace(
        config,
        email=EmailConfig(
            enabled=True,
            secret="a-code-secret-long-enough-for-an-hmac-0123",
            sender="shop@example.com",
            notify_factor_changes=True,
        ),
    )


@configure
@when(OTHER_SERVES_PASSKEYS_ENV)
def serving_passkeys_where_no_step_runs(config: SecurityConfig) -> SecurityConfig:
    """Have ``other`` serve the passkey routes, the realm's factors held all the same."""
    other = replace(config.firewalls["other"], pattern=rf"^({OTHER}|/account/passkeys)")
    return replace(config, firewalls={**config.firewalls, "other": other})
