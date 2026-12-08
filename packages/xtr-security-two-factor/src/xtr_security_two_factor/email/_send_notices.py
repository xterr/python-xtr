"""What a page learns, once, of the last email of a sign-in code: sent, held back, refused.

A code is sent while a response is decided, or by a resend posted from the code
form, and the page showing the form is rendered on a later request. What became
of the email is kept in the session in between — that a code went out again,
how long to wait before another, that the mailer could not send it — and read
by the page once: a reload shows nothing the user already saw.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, cast, final

if TYPE_CHECKING:
    from xtr_http_foundation.session import SessionInterface

__all__ = [
    "SendNotice",
    "note_resent",
    "note_retry_until",
    "note_send_failed",
    "take_send_notice",
]

_KEY: Final = "_two_factor.email_send_notice"
"""The session key the notice is kept under."""


@final
@dataclass(frozen=True, slots=True)
class SendNotice:
    """What became of the last email of a sign-in code, told once.

    Attributes:
        resent: Whether a code was sent again on the user's asking.
        send_failed: Whether the mailer could not send the code.
        retry_until: The Unix time before which no other code is sent, as a
            limit on the codes sent decided it; ``0`` when none did.
    """

    resent: bool = False
    send_failed: bool = False
    retry_until: int = 0


async def note_resent(session: SessionInterface) -> None:
    """Keep that a code was sent again, for the page to tell once."""
    await session.set(_KEY, {"resent": True})


async def note_send_failed(session: SessionInterface) -> None:
    """Keep that the mailer could not send the code, for the page to tell once."""
    await session.set(_KEY, {"send_failed": True})


async def note_retry_until(session: SessionInterface, until: int) -> None:
    """Keep that no other code is sent before the Unix time ``until``."""
    await session.set(_KEY, {"retry_until": until})


async def take_send_notice(session: SessionInterface) -> SendNotice:
    """Return the notice the session keeps, forgetting it; an empty one when none is kept."""
    kept = await session.remove(_KEY)
    if not isinstance(kept, Mapping):
        return SendNotice()
    notice = cast("Mapping[str, object]", kept)
    retry_until = notice.get("retry_until")
    return SendNotice(
        resent=notice.get("resent") is True,
        send_failed=notice.get("send_failed") is True,
        retry_until=retry_until if isinstance(retry_until, int) else 0,
    )
