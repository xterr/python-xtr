"""Which second factors a user holds and began, as an enrolment page shows them."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

__all__ = ["TwoFactorEnrollmentStatus"]


@final
@dataclass(frozen=True, slots=True)
class TwoFactorEnrollmentStatus:
    """Which second factors a user holds and began, for each factor the deployment offers.

    A factor the deployment does not offer reads as not offered, and nothing
    else of it is told. An address is told masked — ``a***@e***.com`` — as
    every page of the step tells one: a status read on a session someone
    else holds gives the address away no more than the code form does.

    Attributes:
        totp_offered: Whether an authenticator app is offered.
        totp_confirmed: Whether the user confirmed an app.
        totp_pending: Whether the user began an app and never confirmed it.
        backup_codes_offered: Whether backup codes are offered.
        backup_codes_remaining: How many of the user's backup codes are not
            spent yet.
        email_offered: Whether codes are sent by email.
        email_recipient: The confirmed address, masked, or ``None``.
        email_pending_recipient: The address begun and not confirmed yet,
            masked, or ``None``.
    """

    totp_offered: bool = False
    totp_confirmed: bool = False
    totp_pending: bool = False
    backup_codes_offered: bool = False
    backup_codes_remaining: int = 0
    email_offered: bool = False
    email_recipient: str | None = None
    email_pending_recipient: str | None = None

    def to_document(self) -> dict[str, object]:
        """Return the status as the JSON document the status route answers with.

        A factor not offered is ``null``.
        """
        return {
            "totp": {"confirmed": self.totp_confirmed, "pending": self.totp_pending}
            if self.totp_offered
            else None,
            "backup_codes": {"remaining": self.backup_codes_remaining}
            if self.backup_codes_offered
            else None,
            "email": {
                "recipient": self.email_recipient,
                "pending": self.email_pending_recipient,
            }
            if self.email_offered
            else None,
        }
