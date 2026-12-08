"""The throttling of the codes a firewall's second step checks, described as inert data."""

from __future__ import annotations

from dataclasses import dataclass

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)

__all__ = ["TwoFactorThrottlingConfig"]


@dataclass(frozen=True, slots=True)
class TwoFactorThrottlingConfig:
    """How many codes an account's pending sign-in may submit, and for how long.

    A code is a few digits: guessed often enough, any code is right, so the
    codes submitted for one account are counted and those over the limit
    refused. The counts are kept by the rate limiter over the storage the
    application registered.

    Attributes:
        secret: The secret the counting keys are derived with — the
            application's to supply, never generated, 32 bytes at least.
            Checked where it is
            used: the step builds and boots without it, and the listener
            counting the codes fails naming ``throttling.secret`` the first
            time it is asked for.
        limit: How many codes one account may submit in a window.
        interval: How long a window of ``limit`` codes lasts —
            ``"15 minutes"``, ``"1 hour 30 minutes"``, or any span the rate
            limiter reads.

    Raises:
        InvalidConfigurationError: When ``limit`` is not positive, or
            ``interval`` is empty.
    """

    secret: str | None = None
    limit: int = 5
    interval: str = "15 minutes"

    def __post_init__(self) -> None:
        """Refuse a limit that accepts no code, and a window that names no span."""
        if self.limit < 1:
            raise InvalidConfigurationError(
                f'The second step\'s "throttling.limit" is {self.limit}; it must accept at least '
                "one code.",
            )
        # Compared, never tested for truth: a value read from the environment is a
        # placeholder until the service needing it is built, and refuses to decide.
        if self.interval == "":
            raise InvalidConfigurationError(
                'The second step\'s "throttling.interval" must not be empty.',
            )
