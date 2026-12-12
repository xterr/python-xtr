"""A user who names the account an authenticator app shows them under."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

__all__ = ["TotpAccountNameInterface"]


@runtime_checkable
class TotpAccountNameInterface(Protocol):
    """Implemented by an application's user class to name the account its authenticator app shows.

    An app lists each enrolment under a label: the account name the
    ``otpauth://`` URI carries. A user's identifier may be opaque — a number,
    a random token — where an email address tells the user which account a
    code is for. The label is only what the app shows: the enrolment is still
    stored, and looked up, under the user's identifier. A user class that does
    not implement this, or answers an empty or blank name, is shown under its
    identifier.
    """

    def get_totp_account_name(self) -> str:
        """Return the account name the user's authenticator app shows."""
        ...
