"""The trusted-browser cookie staged on a request, until a response carries it.

The cookie travels on the request's state bag — the mapping every listener of
the request and the framework's own request share — under a key of this
package's own: the manager stages it while the login is decided, and the
response pass takes it off the bag of the response being sent.
"""

from __future__ import annotations

from collections.abc import MutableMapping
from typing import TYPE_CHECKING, Final, cast

from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from .trusted_device_cookie import TrustedDeviceCookie

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface

__all__ = ["stage_cookie", "take_staged_cookie"]

#: The key the cookie is staged under on the request's state bag.
_KEY: Final = "_xtr_two_factor_trusted_device_cookie"


def stage_cookie(request: ServerRequestInterface, cookie: TrustedDeviceCookie) -> None:
    """Stage ``cookie`` for the response ``request`` is answered with.

    A later stage replaces an earlier one: the cookie the browser ends with is
    the last word. A request carrying no state bag — one no firewall ran for —
    is answered by nothing that writes the cookie, so nothing is staged.
    """
    bag = request.get_attribute(SecurityRequestAttributes.STATE_BAG)
    if isinstance(bag, MutableMapping):
        cast("MutableMapping[str, object]", bag)[_KEY] = cookie


def take_staged_cookie(bag: MutableMapping[str, object]) -> TrustedDeviceCookie | None:
    """Return the cookie staged on the request's state bag ``bag``, taking it away."""
    staged = bag.pop(_KEY, None)
    return staged if isinstance(staged, TrustedDeviceCookie) else None
