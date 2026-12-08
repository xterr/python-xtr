"""An email of the second step the mailer could not send."""

from __future__ import annotations

from typing import final

from .two_factor_error import TwoFactorError

__all__ = ["AuthCodeNotSentError"]


@final
class AuthCodeNotSentError(TwoFactorError):
    """An email carrying a code, or telling of a change, could not be handed over.

    The mailer's transport refused it — a mail server down, a provider
    answering with an error. Neither a failed sign-in nor a fault of the code:
    nothing is kept of a code whose email did not leave, so the code sent
    before stays the live one, and the step answers that the email could not
    be sent — offering the user another try, or another factor. A mailer of
    the application's own raises it for the same reason; any other error it
    raises surfaces as the server error it is.
    """
