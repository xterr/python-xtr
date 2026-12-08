"""The security configuration of each environment the fixture is built in."""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from xtr_dependency_injection import configure, when
from xtr_security.bundle import (
    FirewallConfig,
    FormLoginConfig,
    InMemoryUserProviderConfig,
    JsonLoginConfig,
    PlaintextHasherConfig,
    SecurityConfig,
)
from xtr_security_core import InMemoryUser

from xtr_security_two_factor.bundle import TwoFactorAuthenticatorConfig, TwoFactorThrottlingConfig

__all__ = [
    "CHECKED_CSRF_ENV",
    "LISTED_TWICE_ENV",
    "SHARED_CONTEXT_ENV",
    "STATELESS_ENV",
    "UNCHECKED_CSRF_ENV",
    "UNCOUNTED_ENV",
    "UNTHROTTLED_ENV",
    "a_second_step_counting_its_codes",
    "a_second_step_listed_twice",
    "a_second_step_on_a_stateless_firewall",
    "a_second_step_sharing_its_context",
    "a_second_step_with_a_checked_forgery_token",
    "a_second_step_with_an_unchecked_forgery_token",
    "a_second_step_without_throttling",
    "security",
]

#: A firewall listing the second step twice.
LISTED_TWICE_ENV: Final = "listed_twice"

#: A second step on a firewall that keeps no session.
STATELESS_ENV: Final = "stateless"

#: A second step counting its codes, and no storage to count them in.
UNCOUNTED_ENV: Final = "uncounted"

#: A second step counting nothing, and no storage: nothing is missing.
UNTHROTTLED_ENV: Final = "unthrottled"

#: A code form carrying a forgery token, beside a login form carrying none.
UNCHECKED_CSRF_ENV: Final = "unchecked_csrf"

#: A code form and a login form both carrying a forgery token.
CHECKED_CSRF_ENV: Final = "checked_csrf"

#: A second step whose security context a firewall without the step shares.
SHARED_CONTEXT_ENV: Final = "shared_context"

#: What every environment's throttling counts with.
_THROTTLING: Final = TwoFactorThrottlingConfig(secret="fixture-throttling-secret-of-32-bytes")


def _security(*authenticators: object, stateless: bool = False) -> SecurityConfig:
    """Return a configuration whose one firewall runs ``authenticators``."""
    return SecurityConfig(
        providers={
            "users": InMemoryUserProviderConfig(
                users={"ada": {"password": "secret", "roles": ["ROLE_USER"]}},
            ),
        },
        # The clear-storage hasher is for tests only.
        password_hashers={InMemoryUser: PlaintextHasherConfig()},
        firewalls={
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=stateless,
                provider="users",
                authenticators=authenticators,
            ),
        },
    )


@configure
def security() -> SecurityConfig:
    """A firewall the step serves: a form login, then the step."""
    return _security(
        FormLoginConfig(login_path="/login"),
        TwoFactorAuthenticatorConfig(throttling=_THROTTLING),
    )


@configure
@when(LISTED_TWICE_ENV)
def a_second_step_listed_twice() -> SecurityConfig:
    """List the step twice on one firewall."""
    return _security(
        FormLoginConfig(login_path="/login"),
        TwoFactorAuthenticatorConfig(throttling=_THROTTLING),
        TwoFactorAuthenticatorConfig(check_path="/2fa_check_again", throttling=_THROTTLING),
    )


@configure
@when(STATELESS_ENV)
def a_second_step_on_a_stateless_firewall() -> SecurityConfig:
    """Run the step after a JSON login, on a firewall keeping no session."""
    return _security(
        JsonLoginConfig(check_path="/api/login"),
        TwoFactorAuthenticatorConfig(json=True, throttling=_THROTTLING),
        stateless=True,
    )


@configure
@when(UNCOUNTED_ENV)
def a_second_step_counting_its_codes() -> SecurityConfig:
    """Count the step's codes: the services leave out the storage for this one."""
    return security()


@configure
@when(UNTHROTTLED_ENV)
def a_second_step_without_throttling() -> SecurityConfig:
    """Count nothing: no storage is needed."""
    return _security(
        FormLoginConfig(login_path="/login"),
        TwoFactorAuthenticatorConfig(throttling=None),
    )


@configure
@when(UNCHECKED_CSRF_ENV)
def a_second_step_with_an_unchecked_forgery_token() -> SecurityConfig:
    """Have the code form carry a forgery token, and the login form none."""
    return _security(
        FormLoginConfig(login_path="/login"),
        TwoFactorAuthenticatorConfig(enable_csrf=True, throttling=_THROTTLING),
    )


@configure
@when(CHECKED_CSRF_ENV)
def a_second_step_with_a_checked_forgery_token() -> SecurityConfig:
    """Have both forms carry a forgery token."""
    return _security(
        FormLoginConfig(login_path="/login", enable_csrf=True),
        TwoFactorAuthenticatorConfig(enable_csrf=True, throttling=_THROTTLING),
    )


@configure
@when(SHARED_CONTEXT_ENV)
def a_second_step_sharing_its_context() -> SecurityConfig:
    """Have a firewall without the step read the security context of one running it."""
    config = security()
    admin = FirewallConfig(
        pattern=r"^/admin",
        stateless=False,
        provider="users",
        context_key="main",
        authenticators=(
            FormLoginConfig(login_path="/admin/login", check_path="/admin/login_check"),
        ),
    )
    return replace(config, firewalls={"admin": admin, **config.firewalls})
