"""A fresh sign-in the client demanded, kept in the session for the request returning from it.

When a client demands a fresh sign-in, the prompt step sends the end-user to
the login page and keeps the request to return to in their session; beside it,
it keeps when the demand was made, and why. The request returning — and a
consent form posting it back — is told by being that very request: the same
path, and the same parameters in any order.

A demand is honoured once the request returning from it finds a sign-in made
since; it is kept, marked so, only for the consent form posting that request
back, and forgotten then — or on the next time the request is made again,
which is a request of its own.

Kept in the session, never in the request: the browser carries the request,
and could leave out a parameter of the server's own as easily as add one.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, cast, final
from urllib.parse import parse_qsl

if TYPE_CHECKING:
    from xtr_http_foundation.session import SessionInterface
    from xtr_http_message_contracts import ServerRequestInterface

__all__ = ["SESSION_KEY", "DemandedSignIn", "forget_demand", "keep_demand", "kept_demand"]

#: The session attribute a demand is kept under: one at a time, as the request
#: to return to is.
SESSION_KEY: Final = "_openid_connect_server.demanded_sign_in"


@final
@dataclass(frozen=True, slots=True)
class DemandedSignIn:
    """A fresh sign-in the client demanded: the request to return to, when, and why.

    Attributes:
        target: The request kept to return to, its path and its query.
        asked_at: When the demand was made, in seconds since the epoch.
        reason: What the re-authentication attribute held while the
            end-user signed in again.
        honoured: Whether the request returning from it has found a sign-in
            made since.
    """

    target: str
    asked_at: int
    reason: str
    honoured: bool = False

    def is_returned_to_by(self, request: ServerRequestInterface) -> bool:
        """Tell whether ``request`` is the one kept: its path, and its parameters in any order."""
        path, _, query = self.target.partition("?")
        uri = request.get_uri()
        return uri.get_path() == path and _parameters(uri.get_query()) == _parameters(query)


async def keep_demand(session: SessionInterface, demand: DemandedSignIn) -> None:
    """Keep ``demand`` in ``session``, in place of any kept before."""
    await session.set(
        SESSION_KEY,
        {
            "target": demand.target,
            "asked_at": demand.asked_at,
            "reason": demand.reason,
            "honoured": demand.honoured,
        },
    )


async def forget_demand(session: SessionInterface) -> None:
    """Remove the demand ``session`` keeps, if any."""
    _ = await session.remove(SESSION_KEY)


async def kept_demand(session: SessionInterface) -> DemandedSignIn | None:
    """Return the demand ``session`` keeps, or ``None`` when it keeps none it can read."""
    kept = await session.get(SESSION_KEY)
    if not isinstance(kept, Mapping):
        return None
    fields = cast("Mapping[str, object]", kept)
    target, asked_at, reason = fields.get("target"), fields.get("asked_at"), fields.get("reason")
    honoured = fields.get("honoured", False)
    if (
        not isinstance(target, str)
        or not isinstance(asked_at, int)
        or isinstance(asked_at, bool)
        or not isinstance(reason, str)
        or not isinstance(honoured, bool)
    ):
        return None
    return DemandedSignIn(target, asked_at, reason, honoured=honoured)


def _parameters(query: str) -> list[tuple[str, str]]:
    """Return the parameters ``query`` names, in an order no sender decides."""
    return sorted(parse_qsl(query, keep_blank_values=True))
