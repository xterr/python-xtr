"""What sends a code to a user's email address."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["AuthCodeMailerInterface"]


@runtime_checkable
class AuthCodeMailerInterface(Protocol):
    """Writes and sends the email carrying a code, however the application sends mail.

    The second step decides the code, keeps its hash and counts its sends; this
    only turns it into an email. The one shipped writes it from configurable,
    translatable templates and sends it through the mailer; an application
    wanting its own markup, or its own way of sending mail, names a class of its
    own in ``email.mailer``.
    """

    async def send_auth_code(  # noqa: PLR0913 -- what an email of a code may say
        self,
        recipient: str,
        code: str,
        *,
        lifetime: int,
        user: UserInterface,
        realm: str,
        purpose: str,
    ) -> None:
        """Send ``code`` to ``recipient``.

        Args:
            recipient: The address to send the code to.
            code: The code itself, as the user types it back.
            lifetime: How many seconds the code lasts.
            user: The user the code is sent for.
            realm: The realm the user's second factors are kept under.
            purpose: What the code was sent for: ``sign_in`` or ``enrollment``.

        Raises:
            AuthCodeNotSentError: When the email could not be handed over — a
                mail server down, a provider refusing it. Nothing is kept of
                the code then, and the code sent before stays the live one.
        """
        ...
