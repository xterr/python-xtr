"""What a page learns of the last email of a sign-in code: sent again, or not sent at all.

A code is sent as the code form is announced, or by a resend posted from it,
and the page showing the form reads what became of the email through the
session. That a code went out again on the user's asking is told once: a
reload shows nothing the user already saw. That the mailer could not send the
code is told until a code goes out: until then no code is on its way, and a
page saying otherwise would have the user wait for an email that never comes.
How long until another code may be sent is no notice at all: the sender of
the codes tells it, every time a page asks.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, cast, final

if TYPE_CHECKING:
    from xtr_http_foundation.session import SessionInterface

__all__ = [
    "SendNotice",
    "forget_send_notice",
    "note_resent",
    "note_send_failed",
    "read_send_notice",
]

_KEY: Final = "_two_factor.email_send_notice"
"""The session key the notice is kept under."""


@final
@dataclass(frozen=True, slots=True)
class SendNotice:
    """What became of the last email of a sign-in code.

    Attributes:
        resent: Whether a code was just sent again on the user's asking, told
            once.
        send_failed: Whether the mailer could not send the last code meant to
            go out, told until one does.
    """

    resent: bool = False
    send_failed: bool = False


async def note_resent(session: SessionInterface) -> None:
    """Keep that a code was sent again, for the page to tell once; a failure told before ends."""
    await session.set(_KEY, {"resent": True})


async def forget_send_notice(session: SessionInterface) -> None:
    """Forget what the session keeps of an earlier email: a new sign-in has its own."""
    _ = await session.remove(_KEY)


async def note_send_failed(session: SessionInterface) -> None:
    """Keep that the mailer could not send the code, for the page to tell until one goes out."""
    await session.set(_KEY, {"send_failed": True})


async def read_send_notice(session: SessionInterface) -> SendNotice:
    """Return the notice the session keeps, forgetting a code sent again once it is read."""
    kept = await session.get(_KEY)
    if not isinstance(kept, Mapping):
        return SendNotice()
    notice = cast("Mapping[str, object]", kept)
    read = SendNotice(
        resent=notice.get("resent") is True,
        send_failed=notice.get("send_failed") is True,
    )
    if not read.send_failed:
        _ = await session.remove(_KEY)
    return read
