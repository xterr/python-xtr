"""Checking an authenticator app's code against the current time step and its neighbours."""

from __future__ import annotations

import secrets
from typing import TYPE_CHECKING, Final, final, override

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.twofactor import InvalidToken
from cryptography.hazmat.primitives.twofactor.totp import TOTP
from xtr_clock import SystemClock

from xtr_security_two_factor.exception.invalid_argument_error import InvalidArgumentError

from .totp_authenticator_interface import TotpAuthenticatorInterface

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from cryptography.hazmat.primitives.twofactor.hotp import HOTPHashTypes
    from xtr_clock import ClockInterface

    from .totp_configuration import TotpConfiguration

__all__ = ["TotpAuthenticator"]

SECRET_LENGTH: Final = 20
"""How many random bytes a new secret has: the 160 bits RFC 4226 recommends."""

_HASHES: Final[Mapping[str, Callable[[], HOTPHashTypes]]] = {
    # RFC 6238's default, and the only hash several authenticator apps compute
    # with: HMAC-SHA-1 is not weakened by SHA-1's collisions.
    "sha1": hashes.SHA1,
    "sha256": hashes.SHA256,
    "sha512": hashes.SHA512,
}


@final
class TotpAuthenticator(TotpAuthenticatorInterface):
    """Checks a code on the cryptography package's RFC 6238 implementation.

    A code is weighed against the current time step and ``leeway_steps``
    steps either side of it, so a clock a little off on the phone, or a code
    typed as it was about to change, is still accepted. Each comparison is the
    library's own, made in constant time, and every step of the window is
    compared — none is skipped because an earlier one matched — so how long a
    check takes says nothing of which step matched.

    The current step is read off the clock handed in — the system's unless
    told otherwise, a frozen one in a test.
    """

    __slots__ = ("_clock", "_leeway_steps")

    def __init__(self, leeway_steps: int = 1, clock: ClockInterface | None = None) -> None:
        """Weigh a code against the current step and ``leeway_steps`` either side of it.

        Args:
            leeway_steps: How many time steps before and after the current one
                a code may belong to.
            clock: The reader of the current instant. Defaults to the system
                clock.

        Raises:
            InvalidArgumentError: When ``leeway_steps`` is negative.
        """
        if leeway_steps < 0:
            raise InvalidArgumentError(
                f"The leeway of an authenticator app's codes is a number of time steps, zero or "
                f"more; not {leeway_steps}.",
            )
        self._leeway_steps = leeway_steps
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    @override
    def __repr__(self) -> str:
        """Name the type and the leeway."""
        return f"{type(self).__name__}(leeway_steps={self._leeway_steps})"

    @override
    def check_code(
        self,
        configuration: TotpConfiguration,
        code: str,
        last_used_time_step: int | None = None,
    ) -> int | None:
        """Return the latest time step of the window ``code`` belongs to, or ``None``.

        A code is the digits of its shape and nothing else, spaces aside: any
        other text is no code, and is refused without being compared.
        """
        submitted = "".join(code.split())
        if (
            len(submitted) != configuration.digits
            or not submitted.isascii()
            or not submitted.isdigit()
        ):
            return None
        totp = TOTP(
            configuration.secret,
            configuration.digits,
            _HASHES[configuration.algorithm](),
            configuration.period,
        )
        candidate = submitted.encode("ascii")
        current = int(self._clock.now().timestamp()) // configuration.period
        matched: int | None = None
        for time_step in range(current - self._leeway_steps, current + self._leeway_steps + 1):
            if time_step < 0 or (
                last_used_time_step is not None and time_step <= last_used_time_step
            ):
                continue
            try:
                totp.verify(candidate, time_step * configuration.period)
            except InvalidToken:
                continue
            matched = time_step

        return matched

    @override
    def generate_secret(self) -> bytes:
        """Return 20 random bytes: the 160-bit secret RFC 4226 recommends."""
        return secrets.token_bytes(SECRET_LENGTH)
