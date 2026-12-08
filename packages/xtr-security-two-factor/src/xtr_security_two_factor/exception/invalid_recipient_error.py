"""An email address a user typed that names no mailbox."""

from __future__ import annotations

from typing import final

from .two_factor_error import TwoFactorError

__all__ = ["InvalidRecipientError"]


@final
class InvalidRecipientError(TwoFactorError, ValueError):
    """An address enrolled for codes by email that is not an email address.

    What a user typed, never a fault of the code calling: an enrolment page
    answers it by asking for the address again. Also a :class:`ValueError`,
    because it is a bad value; no authentication error, as no sign-in is
    under way.
    """
