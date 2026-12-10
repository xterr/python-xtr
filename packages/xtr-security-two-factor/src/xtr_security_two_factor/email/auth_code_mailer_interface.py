"""What sends the second step's emails to a user's address: a code, a change told."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["AuthCodeMailerInterface"]


@runtime_checkable
class AuthCodeMailerInterface(Protocol):
    """Writes and sends the emails of the second step, however the application sends mail.

    The second step decides the code, keeps its hash and counts its sends; this
    only turns it into an email — and, when a user's factors change, tells
    their address. The one shipped writes both from configurable, translatable
    templates and sends them through the mailer; an application wanting its
    own markup, or its own way of sending mail, names a class of its own in
    ``email.mailer``.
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

    async def send_factor_changed(
        self,
        recipient: str,
        *,
        user: UserInterface,
        realm: str,
        provider: str,
        change: str,
    ) -> None:
        """Tell ``recipient`` that a second factor of ``user`` changed.

        Sent after the change is stored, to the address confirmed — the one a
        replacement or a removal took away, when it did — so a change the user
        did not make is found out.

        Args:
            recipient: The address to tell.
            user: The user whose factors changed.
            realm: The realm the user's second factors are kept under.
            provider: The factor that changed: ``totp``, ``email``,
                ``backup_codes``, or the kind another package announced —
                ``passkey``, say.
            change: What happened to it: ``enrolled`` or ``removed``.

        Raises:
            AuthCodeNotSentError: When the email could not be handed over; the
                change stands.
        """
        ...
