"""The generic English message each passkey route's refusal carries.

No catalogue ships in this version: the error code beside each is what a page
reads and words for its users.
"""

from __future__ import annotations

from typing import Final

__all__ = [
    "ALREADY_REGISTERED",
    "FORGED",
    "INVALID_CREDENTIAL",
    "INVALID_LABEL",
    "INVALID_REQUEST",
    "LAST_SIGN_IN_METHOD",
    "NOT_FOUND",
    "REGISTRATION_CONFLICT",
    "SECOND_FACTOR_NOT_PROVEN",
    "SIGN_IN_AGAIN",
    "TOO_MANY_REQUESTS",
]

FORGED: Final = "The request was not sent by the page."
SIGN_IN_AGAIN: Final = "Sign in again before changing your passkeys."
SECOND_FACTOR_NOT_PROVEN: Final = "Sign in with your second factor before changing your passkeys."
INVALID_REQUEST: Final = "The request could not be read."
INVALID_CREDENTIAL: Final = "The passkey could not be registered."
INVALID_LABEL: Final = (
    "A passkey's name has 1 to 64 characters, and no control or formatting character."
)
NOT_FOUND: Final = "No such passkey."
REGISTRATION_CONFLICT: Final = "Another registration finished first; ask for new options."
ALREADY_REGISTERED: Final = "This passkey is registered already."
LAST_SIGN_IN_METHOD: Final = "This passkey is your last way to sign in; add another first."
TOO_MANY_REQUESTS: Final = "Too many requests; wait before asking again."
