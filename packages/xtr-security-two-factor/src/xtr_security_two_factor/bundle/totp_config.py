"""Codes from an authenticator app as a second factor, described as inert data."""

from __future__ import annotations

from dataclasses import dataclass

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_two_factor.totp.totp_configuration import ALGORITHMS, MAX_DIGITS, MIN_DIGITS

__all__ = ["TotpConfig"]


@dataclass(frozen=True, slots=True)
class TotpConfig:
    """Whether users may prove the second factor with an authenticator app, and its codes' shape.

    Off unless switched on: an application asks for the factors it offers.
    Switched on, the bundle registers the provider ``totp``, the enrolment
    service, and what they are built over — the enrolments' repository and the
    encrypter of their secrets, which needs ``encryption_keys``.

    The defaults are the shape every authenticator app reads — SHA-1, six
    digits, thirty seconds. Another shape is allowed, but several apps ignore
    it and show codes of the default shape regardless; it applies to the
    enrolments begun after it changed, each enrolment keeping its own.

    Attributes:
        enabled: Whether the factor is offered.
        issuer: The application's name, as the app shows it beside the account.
        server_name: Written after the account in the app's label, behind an
            ``@``, to tell apart accounts of one name on several servers.
        algorithm: The hash a code is computed with: ``sha1``, ``sha256`` or
            ``sha512``.
        digits: How many digits a code has, six to eight.
        period: How many seconds a code lasts.
        leeway_steps: How many periods before and after the current one a code
            may belong to, so a phone whose clock is a little off still signs
            in.

    Raises:
        InvalidConfigurationError: When the hash is none of the three, the
            digits are out of range, the period is not positive, or the leeway
            is negative.
    """

    enabled: bool = False
    issuer: str | None = None
    server_name: str | None = None
    algorithm: str = "sha1"
    digits: int = 6
    period: int = 30
    leeway_steps: int = 1

    def __post_init__(self) -> None:
        """Refuse a shape no authenticator app computes codes in."""
        if self.algorithm not in ALGORITHMS:
            raise InvalidConfigurationError(
                f'The setting "totp.algorithm" is {self.algorithm!r}; name one of '
                f"{', '.join(ALGORITHMS)}.",
            )
        if not MIN_DIGITS <= self.digits <= MAX_DIGITS:
            raise InvalidConfigurationError(
                f'The setting "totp.digits" is {self.digits}; a code has {MIN_DIGITS} to '
                f"{MAX_DIGITS} digits.",
            )
        if self.period < 1:
            raise InvalidConfigurationError(
                f'The setting "totp.period" is {self.period}; a code lasts at least a second.',
            )
        if self.leeway_steps < 0:
            raise InvalidConfigurationError(
                f'The setting "totp.leeway_steps" is {self.leeway_steps}; it counts periods, zero '
                "or more.",
            )
