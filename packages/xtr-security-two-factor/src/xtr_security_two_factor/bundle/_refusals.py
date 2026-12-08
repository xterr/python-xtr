"""The refusals a firewall's second step is checked against once the container is complete.

Each names the firewall and the setting, and says what to change: a
configuration the step cannot keep its promise under would otherwise build, and
fail at the first sign-in — or, worse, read as protection while refusing
nothing. A firewall listing the step twice is refused earlier, by the factory,
before the second set of its services is registered.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_rate_limiter.storage.storage_interface import StorageInterface
from xtr_security.bundle import FormLoginConfig, SecurityConfig

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_two_factor.factory._security_context import security_context_of

from .two_factor_authenticator_config import TwoFactorAuthenticatorConfig
from .two_factor_throttling_config import TwoFactorThrottlingConfig

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_dependency_injection import ContainerBuilder
    from xtr_security.bundle import FirewallConfig

__all__ = [
    "refuse_a_second_step_on_a_stateless_firewall",
    "refuse_a_shared_context_without_the_step",
    "refuse_an_unchecked_forgery_token",
    "refuse_throttling_without_storage",
    "refuse_unservable_firewalls",
]


def refuse_unservable_firewalls(builder: ContainerBuilder) -> None:
    """Refuse every firewall whose second step could not be served as configured.

    Read once the application's services are registered, so a storage the
    application registers itself counts.

    Raises:
        InvalidConfigurationError: When a firewall runs the second step
            without a session; when its throttling has no ``StorageInterface``
            service to count in; when its code form carries a forgery token
            no listener of the firewall checks; or when a firewall that does
            not run a step deciding as this one does reads its security
            context.
    """
    security = builder.get_extension_config(SecurityConfig)
    storage_registered = builder.has(StorageInterface)
    for name, firewall in security.firewalls.items():
        step = _step_of(firewall)
        if not firewall.security or step is None:
            continue
        refuse_a_second_step_on_a_stateless_firewall(name, firewall)
        refuse_throttling_without_storage(name, step, storage_registered=storage_registered)
        refuse_an_unchecked_forgery_token(name, firewall, step)
        refuse_a_shared_context_without_the_step(name, step, security.firewalls)


def refuse_a_second_step_on_a_stateless_firewall(name: str, firewall: FirewallConfig) -> None:
    """Refuse a second step on a firewall that keeps no session.

    A pending sign-in waits in the session between the two steps; on a
    stateless firewall it would be gone by the request carrying the code.

    Raises:
        InvalidConfigurationError: When the firewall is stateless.
    """
    if firewall.stateless:
        raise InvalidConfigurationError(
            f'The second step of the firewall "{name}" keeps a pending sign-in in the session '
            "between the two steps, and a stateless firewall keeps none; set stateless=False.",
        )


def refuse_throttling_without_storage(
    name: str,
    step: TwoFactorAuthenticatorConfig,
    *,
    storage_registered: bool,
) -> None:
    """Refuse a second step counting its codes when nothing is there to count in.

    Raises:
        InvalidConfigurationError: When the step's ``throttling`` is set and no
            ``StorageInterface`` service is registered.
    """
    if step.throttling is not None and not storage_registered:
        raise InvalidConfigurationError(
            f'The second step of the firewall "{name}" counts the codes submitted for an '
            'account under its "throttling", in the application\'s StorageInterface service, '
            "and none is registered; register one, as login throttling needs — or set "
            "throttling=None, which leaves the codes to the guesses of whoever holds a password.",
        )


def refuse_an_unchecked_forgery_token(
    name: str,
    firewall: FirewallConfig,
    step: TwoFactorAuthenticatorConfig,
) -> None:
    """Refuse a code form carrying a forgery token nothing on its firewall checks.

    The security bundle checks the forgery token a passport carries on a
    firewall whose form login carries one, and nowhere else. On another
    firewall the token would never be settled, and every code refused.

    Raises:
        InvalidConfigurationError: When the step's ``enable_csrf`` is set and
            no form login of the firewall carries a forgery token.
    """
    if not step.enable_csrf:
        return
    if any(
        isinstance(authenticator, FormLoginConfig) and authenticator.enable_csrf
        for authenticator in firewall.authenticators
    ):
        return
    raise InvalidConfigurationError(
        f'The second step of the firewall "{name}" sets enable_csrf, and the security bundle '
        "checks a forgery token only on a firewall whose form login carries one; set "
        "enable_csrf=True on the firewall's FormLoginConfig too, or turn it off on its "
        "TwoFactorAuthenticatorConfig.",
    )


def refuse_a_shared_context_without_the_step(
    name: str,
    step: TwoFactorAuthenticatorConfig,
    firewalls: Mapping[str, FirewallConfig],
) -> None:
    """Refuse a security context another firewall reads without a step deciding alike.

    A pending sign-in is kept in the firewall's security context, and every
    firewall naming that context — by its ``context_key``, or by being the
    firewall the context is named after — restores it. Only a firewall running
    the second step holds a pending sign-in back: anywhere else it is a user
    signed in, ``IS_AUTHENTICATED`` granted on its first factor alone.

    And a sign-in begun on one of those firewalls is finished on whichever its
    code is submitted to, so the weakest of their steps would decide every
    sign-in of the context. Their steps must agree on each setting deciding
    what finishes one:

    - ``realm`` — which factors are proven;
    - ``multi_factor`` — every factor enrolled, or any one;
    - ``pending_lifetime`` — how long a pending sign-in may still be finished;
    - ``post_only`` — whether a code sent other than by a POST is checked;
    - ``enable_csrf`` — whether a code must come with a forgery token;
    - ``throttling`` — whether the codes are counted, and its ``limit``,
      ``interval`` and ``secret``: the codes submitted on any of the
      firewalls count in one count of the account, under one key.

    The rest may differ: each firewall's form posts to its own check path,
    under its own field names and forgery-token id, and each answers in its
    own words.

    Raises:
        InvalidConfigurationError: When a firewall that keeps a session and
            secures its requests reads the same context, and runs no second
            step, or one setting one of those otherwise — the message names
            the setting, both firewalls and, but for a secret, both values.
    """
    context = security_context_of(name, firewalls[name])
    for other_name, other in firewalls.items():
        if other_name == name or not other.security or other.stateless:
            continue
        if security_context_of(other_name, other) != context:
            continue
        other_step = _step_of(other)
        if other_step is None:
            raise InvalidConfigurationError(
                f'The second step of the firewall "{name}" keeps a pending sign-in in the '
                f'security context "{context}", which the firewall "{other_name}" reads too and '
                "runs no second step: there, a sign-in owing its second factor would pass for a "
                "signed-in user. Give one of the two firewalls a context_key of its own, or list "
                f'a TwoFactorAuthenticatorConfig on "{other_name}" too, deciding as the one of '
                f'"{name}" does.',
            )
        difference = _difference(name, step, other_name, other_step)
        if difference is None:
            continue
        raise InvalidConfigurationError(
            f'The firewalls "{name}" and "{other_name}" share the security context "{context}", '
            "and each finishes a sign-in the other began, so the weaker of their second steps "
            f"would decide every one; their {difference}. Set it alike on both "
            "TwoFactorAuthenticatorConfig, or give one of the two firewalls a context_key of its "
            "own.",
        )


def _difference(
    name: str,
    step: TwoFactorAuthenticatorConfig,
    other_name: str,
    other_step: TwoFactorAuthenticatorConfig,
) -> str | None:
    """Say the first setting deciding what finishes a sign-in that the two steps set apart.

    Said with how each firewall sets it — but for a secret, which no message
    ever shows; ``None`` when the two steps decide alike.
    """
    compared: list[tuple[str, object, object]] = [
        ("realm", step.realm, other_step.realm),
        ("multi_factor", step.multi_factor, other_step.multi_factor),
        ("pending_lifetime", step.pending_lifetime, other_step.pending_lifetime),
        ("post_only", step.post_only, other_step.post_only),
        ("enable_csrf", step.enable_csrf, other_step.enable_csrf),
    ]
    throttling, other_throttling = step.throttling, other_step.throttling
    if throttling is None or other_throttling is None:
        compared.append(("throttling", throttling, other_throttling))
    else:
        compared.extend(
            (
                ("throttling.limit", throttling.limit, other_throttling.limit),
                ("throttling.interval", throttling.interval, other_throttling.interval),
            ),
        )
    for setting, value, other_value in compared:
        if value != other_value:
            return (
                f'"{setting}" differs: {_shown(value)} on "{name}", '
                f'{_shown(other_value)} on "{other_name}"'
            )
    if (
        throttling is not None
        and other_throttling is not None
        and throttling.secret != other_throttling.secret
    ):
        return '"throttling.secret" differs (a secret is never shown)'
    return None


def _shown(value: object) -> str:
    """Return ``value`` as a refusal shows it: text quoted, a throttling as ``set``."""
    if isinstance(value, str):
        return f'"{value}"'
    if isinstance(value, TwoFactorThrottlingConfig):
        return "set"
    return str(value)


def _step_of(firewall: FirewallConfig) -> TwoFactorAuthenticatorConfig | None:
    """Return the second step ``firewall`` lists, or ``None`` when it lists none."""
    return next(
        (
            authenticator
            for authenticator in firewall.authenticators
            if isinstance(authenticator, TwoFactorAuthenticatorConfig)
        ),
        None,
    )
