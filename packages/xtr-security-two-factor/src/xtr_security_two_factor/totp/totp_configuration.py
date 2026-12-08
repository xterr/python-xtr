"""The shape of an authenticator app's codes, and the secret they are computed from."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final, final

from xtr_security_two_factor.exception.invalid_argument_error import InvalidArgumentError

__all__ = [
    "ALGORITHMS",
    "MAX_DIGITS",
    "MIN_DIGITS",
    "MIN_SECRET_LENGTH",
    "TotpConfiguration",
]

ALGORITHMS: Final = ("sha1", "sha256", "sha512")
"""The hashes a code may be computed with, as RFC 6238 names them."""

MIN_DIGITS: Final = 6
"""The fewest digits a code may have: RFC 4226 asks for six at least."""

MAX_DIGITS: Final = 8
"""The most digits a code may have."""

MIN_SECRET_LENGTH: Final = 16
"""The fewest bytes a secret may have: 128 bits, as the HMAC underneath requires."""


@final
@dataclass(frozen=True, slots=True)
class TotpConfiguration:
    """One authenticator app's codes: the secret, the hash, how many digits, how long each lasts.

    The defaults — SHA-1, six digits, thirty seconds — are the shape every
    authenticator app reads; another shape is allowed, but several apps ignore
    it and show codes of the default shape regardless.

    Attributes:
        secret: The secret every code is computed from, in the clear: kept
            out of the text form.
        algorithm: The hash a code is computed with: ``sha1``, ``sha256`` or
            ``sha512``.
        digits: How many digits a code has, six to eight.
        period: How many seconds a code lasts: the length of one time step.

    Raises:
        InvalidArgumentError: When the secret is shorter than 16 bytes, the
            hash is none of the three, the digits are out of range, or the
            period is not a positive number of seconds.
    """

    secret: bytes = field(repr=False)
    algorithm: str = "sha1"
    digits: int = 6
    period: int = 30

    def __post_init__(self) -> None:
        """Refuse a shape no authenticator app computes codes in."""
        if len(self.secret) < MIN_SECRET_LENGTH:
            raise InvalidArgumentError(
                f"An authenticator app's secret takes {MIN_SECRET_LENGTH} bytes at least; this one "
                f"has {len(self.secret)}.",
            )
        if self.algorithm not in ALGORITHMS:
            raise InvalidArgumentError(
                f"An authenticator app's codes are computed with one of {', '.join(ALGORITHMS)}; "
                f"not {self.algorithm!r}.",
            )
        if not MIN_DIGITS <= self.digits <= MAX_DIGITS:
            raise InvalidArgumentError(
                f"An authenticator app's code has {MIN_DIGITS} to {MAX_DIGITS} digits; not "
                f"{self.digits}.",
            )
        if self.period < 1:
            raise InvalidArgumentError(
                f"An authenticator app's code lasts at least a second; not {self.period}.",
            )
