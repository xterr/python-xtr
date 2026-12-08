"""Building what the codes sent by email are hashed and counted under.

The codes are hashed, and the sends counted, under ``email.secret``, a setting
only the application can supply: the step builds and boots without it, and the
first code sent or checked names it. So is a secret one of the step's other
settings holds too — the firewalls' throttling, the trusted browsers', the
encryption keys. Each travels as the deployment wrote it, placeholders and all:
the container reads the environment they stand for when it calls the factory.

Every factory here states its annotations as objects: the container reads them
to fill each parameter.
"""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

from xtr_clock import ClockInterface
from xtr_dependency_injection import named_factory
from xtr_rate_limiter import LimiterConfig, RateLimiterFactory
from xtr_rate_limiter.storage.storage_interface import StorageInterface
from xtr_security.bundle import SecurityConfig

from xtr_security_two_factor.email.email_code_hasher import EmailCodeHasher
from xtr_security_two_factor.email.email_send_limiter import EmailSendLimiter

from .two_factor_authenticator_config import TwoFactorAuthenticatorConfig

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from xtr_dependency_injection import ContainerBuilder
    from xtr_lock import LockFactory

    from .email_config import EmailConfig
    from .email_send_limit_config import EmailSendLimitConfig
    from .trusted_device_config import TrustedDeviceConfig

__all__ = ["email_code_hasher", "email_send_limiter", "throttling_secrets_of"]


def throttling_secrets_of(builder: ContainerBuilder) -> tuple[str, ...]:
    """Return the secret every firewall's second step counts its codes under, as written."""
    security = builder.get_extension_config(SecurityConfig)
    return tuple(
        step.throttling.secret
        for firewall in security.firewalls.values()
        for step in firewall.authenticators
        if isinstance(step, TwoFactorAuthenticatorConfig)
        and step.throttling is not None
        and step.throttling.secret is not None
    )


def _other_secrets(
    throttling_secrets: Sequence[str],
    trusted_device_secret: str | Sequence[str] | None,
    encryption_keys: Sequence[str],
) -> dict[str, tuple[str, ...]]:
    """Return the secrets the step's other settings hold, by setting name."""
    trusted = (
        (trusted_device_secret,)
        if isinstance(trusted_device_secret, str)
        else tuple(trusted_device_secret or ())
    )
    return {
        "throttling.secret": tuple(throttling_secrets),
        "trusted_device.secret": trusted,
        "encryption_keys": tuple(encryption_keys),
    }


def email_code_hasher(
    email: EmailConfig,
    throttling_secrets: tuple[str, ...],
    trusted_device: TrustedDeviceConfig,
    encryption_keys: tuple[str, ...],
) -> Callable[[], EmailCodeHasher]:
    """Return the factory of the hasher the codes are kept under."""

    def two_factor_email_code_hasher() -> EmailCodeHasher:
        return EmailCodeHasher(
            email.secret,
            other_secrets=_other_secrets(
                throttling_secrets,
                trusted_device.secret,
                encryption_keys,
            ),
        )

    two_factor_email_code_hasher.__annotations__ = {"return": EmailCodeHasher}
    return named_factory(two_factor_email_code_hasher, "two_factor_email_code_hasher")


def email_send_limiter(
    email: EmailConfig,
    throttling_secrets: tuple[str, ...],
    trusted_device: TrustedDeviceConfig,
    encryption_keys: tuple[str, ...],
    *,
    lock_active: bool,
) -> Callable[..., EmailSendLimiter]:
    """Return the factory of what holds the codes back, over the application's storage.

    Three counts: the send slot — one code per ``resend_interval``, none
    when it is ``0`` — and the two limits. With the lock bundle active, the
    counts lock through its default factory, so counts shared across
    processes are read and written by one of them at a time; without it,
    within this process only.
    """
    resend_interval = email.resend_interval
    send_limit = email.send_limit
    recipient_send_limit = email.recipient_send_limit

    def two_factor_email_send_limiter(
        storage: StorageInterface,
        clock: ClockInterface,
        lock_factory: LockFactory | None = None,
    ) -> EmailSendLimiter:
        return EmailSendLimiter(
            RateLimiterFactory(
                "two_factor_email_resend",
                LimiterConfig("fixed_window", limit=1, interval=timedelta(seconds=resend_interval))
                if resend_interval > 0
                else LimiterConfig("no_limit"),
                storage,
                lock_factory,
                clock=clock,
            ),
            _limiter_factory(
                "two_factor_email_send",
                send_limit,
                storage,
                lock_factory,
                clock,
            ),
            _limiter_factory(
                "two_factor_email_recipient_send",
                recipient_send_limit,
                storage,
                lock_factory,
                clock,
            ),
            email.secret,
            other_secrets=_other_secrets(
                throttling_secrets,
                trusted_device.secret,
                encryption_keys,
            ),
            clock=clock,
        )

    annotations: dict[str, object] = {
        "storage": StorageInterface,
        "clock": ClockInterface,
        "return": EmailSendLimiter,
    }
    # Named only when its bundle is active, and never as an optional: the
    # container leaves a parameter annotated ``T | None`` to its default.
    if lock_active:
        from xtr_lock import LockFactory  # noqa: PLC0415 — only with the lock bundle active

        annotations["lock_factory"] = LockFactory
    two_factor_email_send_limiter.__annotations__ = annotations
    return named_factory(two_factor_email_send_limiter, "two_factor_email_send_limiter")


def _limiter_factory(
    limiter_name: str,
    limit: EmailSendLimitConfig,
    storage: StorageInterface,
    lock_factory: LockFactory | None,
    clock: ClockInterface,
) -> RateLimiterFactory:
    """Return the factory of the limiters counting under ``limit``, a fixed window."""
    return RateLimiterFactory(
        limiter_name,
        LimiterConfig("fixed_window", limit=limit.limit, interval=limit.interval),
        storage,
        lock_factory,
        clock=clock,
    )
