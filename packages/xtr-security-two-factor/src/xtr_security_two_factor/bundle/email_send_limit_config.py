"""How many codes may be emailed in a window, described as inert data."""

from __future__ import annotations

from dataclasses import dataclass

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)

__all__ = ["EmailSendLimitConfig"]


@dataclass(frozen=True, slots=True)
class EmailSendLimitConfig:
    """How many codes may be sent by email in a window, before the rest are refused.

    An email costs the application and lands in somebody's inbox: whoever holds
    a password, or reaches an enrolment, could otherwise have the step send
    mail without end. The sends are counted by the rate limiter, over the
    storage the application registered.

    Attributes:
        limit: How many codes may be sent in a window.
        interval: How long a window lasts — ``"1 hour"``, or any span the rate
            limiter reads.

    Raises:
        InvalidConfigurationError: When ``limit`` is not positive, or
            ``interval`` is empty.
    """

    limit: int
    interval: str = "1 hour"

    def __post_init__(self) -> None:
        """Refuse a limit that sends nothing, and a window that names no span."""
        if self.limit < 1:
            raise InvalidConfigurationError(
                f"An email send limit of {self.limit} sends nothing; it must allow at least one "
                "code.",
            )
        # Compared, never tested for truth: a value read from the environment is a
        # placeholder until the service needing it is built, and refuses to decide.
        if self.interval == "":
            raise InvalidConfigurationError("An email send limit's interval must not be empty.")
