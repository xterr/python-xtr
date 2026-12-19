"""Writing the staged trusted-browser cookie onto the response about to leave."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_event_dispatcher import EventSubscriberInterface
from xtr_http_kernel.event.response_event import ResponseEvent

from ._staged_cookie import take_staged_cookie

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_event_dispatcher import SubscribedEvents

__all__ = ["PRIORITY", "TrustedDeviceCookieListener"]

#: The priority the cookie is written at: the default, the stage the
#: remember-me cookie is written at — late enough that every login of the
#: request staged what it had to.
PRIORITY: Final = 0

#: The header a cookie travels to a browser in, set or cleared.
_SET_COOKIE: Final = "Set-Cookie"


@final
class TrustedDeviceCookieListener(EventSubscriberInterface):
    """Writes the trusted-browser cookie a request staged onto its response.

    The browser is trusted, honoured or forgotten while a login is decided,
    before any response exists, and the response finally sent may be a
    redirect a success handler made — so the cookie is staged on the
    request, and this listener, on the lifecycle's response event, appends it
    to whatever headers are about to leave, beside every other cookie. A
    request that staged nothing is left as it is.

    A server error carries the cookie too: the record already holds the
    validator it carries, or no longer exists, and a browser left holding the
    one the record replaced would be read, once the grace ran out, as a copied
    cookie — every browser of the user forgotten.

    One for the application, on the main dispatcher: the staged cookie names
    nothing of a firewall, and each request stages its own.
    """

    __slots__ = ()

    @classmethod
    @override
    def get_subscribed_events(cls) -> Mapping[str | type, SubscribedEvents]:
        """Listen to the response event, at :data:`PRIORITY`."""
        return {ResponseEvent: ("on_kernel_response", PRIORITY)}

    def on_kernel_response(self, event: ResponseEvent) -> None:
        """Append the staged cookie to the headers about to leave."""
        cookie = take_staged_cookie(event.state)
        if cookie is not None:
            event.headers.append(_SET_COOKIE, cookie.header_value())
