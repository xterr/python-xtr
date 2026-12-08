"""What asking for a sign-in code again came to."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

__all__ = ["EmailResendResult"]


@final
@dataclass(frozen=True, slots=True)
class EmailResendResult:
    """What asking for a sign-in code again came to: sent, held back, or not sent.

    One of four, told apart by the attributes: a fresh code went out
    (``sent``); one was held back, the last too recent or a limit on the
    codes sent reached (``retry_after`` seconds to wait); the mailer could
    not send it (``send_failed``); or the user has no confirmed address left
    to send one to (none of them). Whenever nothing went out, the code sent
    before stays the live one.

    Attributes:
        sent: Whether a fresh code went out, replacing the one sent before.
        retry_after: How many seconds must pass before another code may be
            sent, when one was held back; ``0`` otherwise.
        send_failed: Whether the mailer could not send the code.
    """

    sent: bool
    retry_after: int = 0
    send_failed: bool = False
