"""The login throttling a firewall counts its attempts under, built over the application's services.

Boots the fixture — a firewall throttling its logins over the counters the
application registered — and reads back what the throttling listener was built
with: the application's clock, the one a test freezes, which the counts and the
minutes a refused attempt waits are read on; and, with the lock bundle active,
that bundle's default lock factory, which the counts are taken under.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Final, cast

import pytest
from xtr_clock import Clock, ClockInterface, MockClock
from xtr_dependency_injection import Kernel
from xtr_dependency_injection.testing import boot_for_test
from xtr_lock import LockFactory
from xtr_lock.bundle import LockBundle
from xtr_rate_limiter import RateLimiterFactory
from xtr_security_http import DefaultLoginRateLimiter, LoginThrottlingListener

from xtr_security.bundle import SecurityBundle, firewall_dispatcher_name

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_dependency_injection.bundle.bundle import AnyBundle
    from xtr_service_contracts import ContainerInterface

pytestmark = pytest.mark.anyio

#: Where the application's clock is frozen.
_NOW: Final = datetime(2026, 12, 8, 9, 0, tzinfo=UTC)


def _kernel(*, lock: bool = False) -> Kernel:
    """Return a kernel of the fixture, with the lock bundle listed when ``lock`` asks for it."""
    bundles: dict[type[AnyBundle], Mapping[str, bool]] = {SecurityBundle: {"all": True}}
    if lock:
        bundles[LockBundle] = {"all": True}
    return Kernel("tests.fixtures.remember_me_app", env="test", bundles=bundles)


async def _throttling_listener(container: ContainerInterface) -> LoginThrottlingListener:
    """Return the listener counting the login attempts of the fixture's firewall."""
    return await container.get(LoginThrottlingListener, firewall_dispatcher_name("main"))


def _limiter_factories(listener: LoginThrottlingListener) -> tuple[RateLimiterFactory, ...]:
    """Return the factories of the two limiters the listener counts under."""
    limiter = cast("DefaultLoginRateLimiter", listener._limiter)
    return (
        cast("RateLimiterFactory", limiter._global_factory),
        cast("RateLimiterFactory", limiter._local_factory),
    )


async def test_the_attempts_are_counted_on_the_applications_clock() -> None:
    frozen = Clock(MockClock(_NOW))

    async with await boot_for_test(_kernel(), overrides={Clock: frozen}) as booted:
        application_clock = await booted.container.get(ClockInterface)
        listener = await _throttling_listener(booted.container)

    assert application_clock is frozen
    assert listener._clock is frozen
    assert all(factory._clock is frozen for factory in _limiter_factories(listener))


async def test_the_attempts_are_counted_under_the_lock_bundles_factory() -> None:
    async with await boot_for_test(_kernel(lock=True)) as booted:
        lock_factory = await booted.container.get(LockFactory)
        listener = await _throttling_listener(booted.container)

    assert all(factory._lock_factory is lock_factory for factory in _limiter_factories(listener))
