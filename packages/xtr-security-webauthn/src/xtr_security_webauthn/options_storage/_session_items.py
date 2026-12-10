"""The pending options a session keeps: where they wait, and how a ceremony's are dropped.

The session storage keeps them there, and the listeners dropping a session's
pending registrations at a sign-in or a sign-out reach them there too, so both
read the one attribute the same way.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast

if TYPE_CHECKING:
    from xtr_http_foundation import Session

__all__ = ["PENDING_KEY", "drop_pending", "pending_documents"]

PENDING_KEY: Final = "_webauthn_options"
"""The session attribute the items wait under, as a list of plain JSON documents."""


async def pending_documents(session: Session) -> list[object]:
    """Return the documents of the items waiting in ``session``, oldest first."""
    pending = await session.get(PENDING_KEY)
    if not isinstance(pending, list):
        return []
    return list(cast("list[object]", pending))


async def drop_pending(session: Session, *, ceremony: str | None = None) -> None:
    """Drop the items of ``ceremony`` waiting in ``session`` — every item when it is ``None``.

    A session holding none is left as it is: nothing is written to it.

    Args:
        session: The session the items wait in.
        ceremony: ``"login"`` or ``"registration"`` — the last part of an
            item's scope — or ``None`` for both.
    """
    pending = await pending_documents(session)
    if ceremony is None:
        kept: list[object] = []
    else:
        kept = [document for document in pending if not _of_ceremony(document, ceremony)]
    if len(kept) != len(pending):
        await session.set(PENDING_KEY, kept)


def _of_ceremony(document: object, ceremony: str) -> bool:
    """Tell whether an item's document names a scope of ``ceremony``."""
    if not isinstance(document, dict):
        return False
    scope = cast("dict[str, object]", document).get("scope")
    return isinstance(scope, str) and scope.endswith(f":{ceremony}")
