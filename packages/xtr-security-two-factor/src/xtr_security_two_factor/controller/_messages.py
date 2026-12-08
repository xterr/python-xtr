"""The generic messages the step's routes tell a client speaking JSON, by what went wrong.

Each is a key of the step's translation domain — translated when a translator
is active, sent as written otherwise — and says what the user can do about it,
never more of the account than the client already knows.
"""

from __future__ import annotations

from typing import Final

__all__ = [
    "FORGED",
    "INVALID_ADDRESS",
    "INVALID_CODE",
    "NOTHING_BEGUN",
    "NOT_ENROLLED",
    "NO_ADDRESS",
    "SECOND_FACTOR_NOT_PROVEN",
    "SEND_FAILED",
    "SIGN_IN_AGAIN",
    "TOO_MANY_CODES",
    "TOO_SOON",
]

TOO_SOON: Final = "Wait a moment before asking for another code."
"""Asked for a code again too soon, or past a limit on the codes sent."""

SEND_FAILED: Final = "The code could not be sent. Try again later, or sign in another way."
"""The mailer could not send the code."""

NO_ADDRESS: Final = "There is no confirmed email address to send a code to."
"""A code asked for, with no address to send it to."""

INVALID_CODE: Final = "The verification code is not valid."
"""A code confirming an enrolment that is wrong, ended or spent."""

TOO_MANY_CODES: Final = "Too many codes were tried. Wait before trying again."
"""A code confirming an enrolment past the account's limit."""

NOTHING_BEGUN: Final = "Nothing is waiting to be confirmed. Begin again."
"""A confirmation, or a code asked for again, with no enrolment begun."""

NOT_ENROLLED: Final = "This second factor is not enrolled."
"""A factor removed that the user does not hold."""

INVALID_ADDRESS: Final = "The email address is not valid."
"""An address enrolled that is no email address."""

FORGED: Final = "The request could not be verified. Reload the page and try again."
"""A request carrying neither a valid forgery token nor a JSON body."""

SECOND_FACTOR_NOT_PROVEN: Final = (
    "This sign-in did not prove a second factor, so it cannot change them. Sign in with one."
)
"""A sign-in whose second step was skipped, changing the factors."""

SIGN_IN_AGAIN: Final = "Sign in again to change your second factors."
"""A sign-in too old to change the factors."""
