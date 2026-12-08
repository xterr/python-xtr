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

from .two_factor_authenticator_config import TwoFactorAuthenticatorConfig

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
            not run the same step reads its security context.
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
    """Refuse a security context another firewall reads without running the same step.

    A pending sign-in is kept in the firewall's security context, and every
    firewall naming that context — by its ``context_key``, or by being the
    firewall the context is named after — restores it. Only a firewall running
    the second step holds a pending sign-in back: anywhere else it is a user
    signed in, ``IS_AUTHENTICATED`` granted on its first factor alone. And a
    step under another realm would prove factors the sign-in never asked for.

    Raises:
        InvalidConfigurationError: When a firewall that keeps a session and
            secures its requests reads the same context, and runs no second
            step or runs it under another realm.
    """
    context = _context_of(name, firewalls[name])
    for other_name, other in firewalls.items():
        if other_name == name or not other.security or other.stateless:
            continue
        if _context_of(other_name, other) != context:
            continue
        other_step = _step_of(other)
        if other_step is None:
            reason = "runs no second step"
        elif other_step.realm != step.realm:
            reason = (
                f'runs its second step under the realm "{other_step.realm}", not "{step.realm}"'
            )
        else:
            continue
        raise InvalidConfigurationError(
            f'The second step of the firewall "{name}" keeps a pending sign-in in the security '
            f'context "{context}", which the firewall "{other_name}" reads too and {reason}, '
            ": there, a sign-in owing its second factor would pass for a signed-in user, or "
            "prove factors it never asked for. Give one of the two firewalls a context_key of "
            f'its own, or list a TwoFactorAuthenticatorConfig(realm="{step.realm}") on '
            f'"{other_name}" too.',
        )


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


def _context_of(name: str, firewall: FirewallConfig) -> str:
    """Return the security context the firewall ``name`` keeps its token in."""
    return firewall.context_key if firewall.context_key is not None else name
