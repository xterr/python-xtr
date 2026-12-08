"""What a log may say of an email of the step that could not be sent.

A transport refusing an email answers in its own words, and those may carry the
address, the server's reply quoting it, or more of the email than its recipient
should share with whoever reads the logs. A log says what kind of error it was
— the transport's own type, where it is the cause — and where the email was
going, masked as a code page shows it: enough to find the failing mailer and
the account it touched, nothing to read the address back from.
"""

from __future__ import annotations

from ._masked_recipient import masked_recipient

__all__ = ["failure_report"]


def failure_report(error: BaseException, recipient: str) -> dict[str, str]:
    """Return what a log says of ``error``, an email to ``recipient`` not sent: types, masked."""
    cause = error.__cause__ if error.__cause__ is not None else error
    return {"error": type(cause).__name__, "recipient": masked_recipient(recipient)}
