"""What checks a code from an authenticator app, and draws the secret one is enrolled with."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from .totp_configuration import TotpConfiguration

__all__ = ["TotpAuthenticatorInterface"]


@runtime_checkable
class TotpAuthenticatorInterface(Protocol):
    """Checks a time-based one-time code, and draws new secrets.

    A check answers the time step the code belongs to rather than a plain yes:
    a code is good once, and whoever accepts it records that step so the same
    code — or one older — is never accepted again.
    """

    def check_code(
        self,
        configuration: TotpConfiguration,
        code: str,
        last_used_time_step: int | None = None,
    ) -> int | None:
        """Return the time step ``code`` belongs to, or ``None`` when it belongs to none.

        Args:
            configuration: The secret and the shape of the codes.
            code: The code as it was typed; spaces inside it are ignored.
            last_used_time_step: The step of the last code accepted, when the
                caller wants that step and every earlier one left out.
        """
        ...

    def generate_secret(self) -> bytes:
        """Return a new random secret to enrol an authenticator app with."""
        ...
