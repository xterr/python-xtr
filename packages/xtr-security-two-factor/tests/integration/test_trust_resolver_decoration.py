"""Which key a decoration of the trust resolver targets, for every reader to read through it.

The security bundle registers the core resolver under its class — built by a
factory over the application's clock, or as an instance where no clock is —
and makes the interface every reader asks for an alias of it. The container
looks a decoration's target up among the definitions, before any alias
becomes one: a decoration of the interface finds nothing to decorate, while a
decoration of the class reaches everyone asking for the interface, the
authenticated voter among them. The container holds a decoration of a class to
be one of that class, which is why the decorator derives from the core
resolver.
"""

from __future__ import annotations

import pytest
from xtr_clock.bundle import ClockBundle
from xtr_dependency_injection import Kernel, unit_of_work
from xtr_dependency_injection.exception import UnknownServiceError
from xtr_security.bundle import SecurityBundle
from xtr_security_core.authentication.authentication_trust_resolver_interface import (
    AuthenticationTrustResolverInterface,
)
from xtr_security_core.authorization.access_decision_manager_interface import (
    AccessDecisionManagerInterface,
)

from tests.fixtures.trust_resolver_decoration.instance_bundle import InstanceTrustResolverBundle
from tests.support.sign_in import a_first_factor_token
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authentication.two_factor_authentication_trust_resolver import (
    TwoFactorAuthenticationTrustResolver,
)

pytestmark = pytest.mark.anyio

_FIXTURES = "tests.fixtures.trust_resolver_decoration"


def _security_kernel(decoration: str | None) -> Kernel:
    """Return a kernel of the security bundle, scanning the module ``decoration`` alone, if any."""
    return Kernel(
        _FIXTURES,
        env="test",
        bundles={SecurityBundle: {"all": True}, ClockBundle: {"all": True}},
        resources=(f"{_FIXTURES}.{decoration}",) if decoration is not None else (),
    )


async def _fully_authenticated(kernel: Kernel, token: TwoFactorToken) -> bool:
    """Tell whether the decision manager of ``kernel`` grants ``token`` a finished sign-in."""
    async with await kernel.boot() as booted, unit_of_work(booted.container) as unit:
        manager = await unit.get(AccessDecisionManagerInterface)
        return await manager.decide(token, ["IS_AUTHENTICATED_FULLY"])


def _pending() -> TwoFactorToken:
    return TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000)


async def test_a_decoration_of_the_resolver_class_is_what_the_interface_resolves_to() -> None:
    async with await _security_kernel("decorating_the_class").boot() as booted:
        resolver = await booted.container.get(AuthenticationTrustResolverInterface)

    assert isinstance(resolver, TwoFactorAuthenticationTrustResolver)


async def test_without_the_decoration_a_pending_sign_in_counts_as_finished() -> None:
    """The reason for the decoration: the core resolver sees a user on the pending token."""
    assert await _fully_authenticated(_security_kernel(None), _pending())


async def test_the_authenticated_voter_reads_a_pending_token_through_the_decoration() -> None:
    assert not await _fully_authenticated(_security_kernel("decorating_the_class"), _pending())


async def test_a_pending_sign_in_is_still_authenticated_through_the_decoration() -> None:
    async with (
        await _security_kernel("decorating_the_class").boot() as booted,
        unit_of_work(booted.container) as unit,
    ):
        manager = await unit.get(AccessDecisionManagerInterface)

        assert await manager.decide(_pending(), ["IS_AUTHENTICATED"])


async def test_a_resolver_registered_as_an_instance_is_decorated_too() -> None:
    kernel = Kernel(
        _FIXTURES,
        env="test",
        bundles={InstanceTrustResolverBundle: {"all": True}},
        resources=(f"{_FIXTURES}.decorating_the_class",),
    )

    async with await kernel.boot() as booted:
        resolver = await booted.container.get(AuthenticationTrustResolverInterface)

    assert isinstance(resolver, TwoFactorAuthenticationTrustResolver)


def test_a_decoration_of_the_interface_finds_nothing_to_decorate() -> None:
    with pytest.raises(UnknownServiceError, match="AuthenticationTrustResolverInterface"):
        _ = _security_kernel("decorating_the_interface").build()
