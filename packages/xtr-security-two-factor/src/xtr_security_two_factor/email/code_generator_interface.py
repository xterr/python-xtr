"""What sends a user a fresh code by email."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.model.email_credential_interface import EmailCredentialInterface

__all__ = ["CodeGeneratorInterface"]


@runtime_checkable
class CodeGeneratorInterface(Protocol):
    """Makes a code, keeps it as a keyed hash, and emails it — unless it is too soon.

    Every code the step emails is sent through this: the one a sign-in owes,
    one sent again, one proving an address being enrolled. So the wait between
    two codes and the limits on how many are sent apply to each of them alike.
    """

    async def generate_and_send(
        self,
        user: UserInterface,
        credential: EmailCredentialInterface,
        purpose: str,
    ) -> int:
        """Send ``user`` a fresh code for ``purpose``, at the address ``credential`` holds.

        A code sent before for the same purpose stops working once the new one
        is kept. Nothing is sent, and the code sent before keeps working, when
        the last one went out less than the resend interval ago or a limit on
        the codes sent refuses another.

        Returns:
            ``0`` when the code was sent; otherwise how many seconds must
            pass before one may be.

        Raises:
            AuthCodeNotSentError: When the mailer could not send the email:
                nothing is kept, and the code sent before stays the live one.
        """
        ...
