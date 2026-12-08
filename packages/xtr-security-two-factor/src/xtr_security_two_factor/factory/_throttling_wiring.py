"""Registering the listener that counts the codes one firewall's second step checks.

The codes submitted for an account count under a limit of their own, kept by
the rate limiter over the storage the application registered — the same
storage every other limiter of the application counts in. The counting keys
are derived from a secret the application supplies: the step builds and boots
without it, and the listener fails naming it the first time it is asked for.

The limit is the security context's rather than the firewall's: every firewall
sharing a context finishes the sign-ins pending on it, so all of them count an
account's codes in one count.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated

from xtr_clock import ClockInterface
from xtr_dependency_injection import Target, named_factory
from xtr_event_dispatcher.bundle import SUBSCRIBER_TAG
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_rate_limiter import LimiterConfig, RateLimiterFactory
from xtr_rate_limiter.storage.storage_interface import StorageInterface
from xtr_security.bundle import firewall_dispatcher_name

from xtr_security_two_factor.event_listener.two_factor_throttling_listener import (
    TwoFactorThrottlingListener,
)

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceConfigurator
    from xtr_lock import LockFactory

    from xtr_security_two_factor.bundle.two_factor_authenticator_config import (
        TwoFactorAuthenticatorConfig,
    )

__all__ = ["register_throttling"]


def register_throttling(  # noqa: PLR0913 -- the firewall, its settings and context, and the two peers its wiring reads
    services: ServiceConfigurator,
    firewall_name: str,
    settings: TwoFactorAuthenticatorConfig,
    *,
    context_key: str,
    lock_active: bool,
    clock_active: bool,
) -> None:
    """Register the listener counting the firewall's codes, unless its throttling is off.

    The listener runs on the firewall's own dispatcher, ahead of every check a
    passport answers to but the login throttling. Its limit is its own — a
    fixed window per account and realm — named after the security context
    ``context_key``, so the firewalls sharing it count in one count, and
    built over the application's storage when the listener is first asked
    for. With the lock bundle active, the limit locks through its default
    factory, so a count shared across processes is read and written by one of
    them at a time; without it, it locks within this process only. With the
    clock bundle active, the codes are counted on the application's clock.
    """
    throttling = settings.throttling
    if throttling is None:
        return
    dispatcher = firewall_dispatcher_name(firewall_name)
    limiter_name = f"{context_key}#two_factor_throttling"

    def two_factor_throttling_listener(
        storage: StorageInterface,
        clock: ClockInterface | None = None,
        firewall_dispatcher: EventDispatcherInterface | None = None,
        lock_factory: LockFactory | None = None,
    ) -> TwoFactorThrottlingListener:
        return TwoFactorThrottlingListener(
            RateLimiterFactory(
                limiter_name,
                LimiterConfig("fixed_window", limit=throttling.limit, interval=throttling.interval),
                storage,
                lock_factory,
                clock=clock,
            ),
            throttling.secret,
            firewall_name=firewall_name,
            context_key=context_key,
            realm=settings.realm,
            limiter_name=limiter_name,
            event_dispatcher=firewall_dispatcher,
            clock=clock,
        )

    annotations: dict[str, object] = {
        "storage": StorageInterface,
        "firewall_dispatcher": Annotated[EventDispatcherInterface, Target(dispatcher)],
        "return": TwoFactorThrottlingListener,
    }
    # Named only when its bundle is active, and never as an optional: the
    # container leaves a parameter annotated ``T | None`` to its default.
    if clock_active:
        annotations["clock"] = ClockInterface
    if lock_active:
        from xtr_lock import LockFactory  # noqa: PLC0415 — only with the lock bundle active

        annotations["lock_factory"] = LockFactory
    two_factor_throttling_listener.__annotations__ = annotations
    _ = services.set(
        named_factory(
            two_factor_throttling_listener,
            f"two_factor_throttling_listener_{firewall_name}",
        ),
        qualifier=dispatcher,
    ).add_tag(SUBSCRIBER_TAG, dispatcher=dispatcher)
