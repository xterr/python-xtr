"""Responses say how much of their URL a link followed from them may reveal."""

from __future__ import annotations

# The container reads the constructor's annotations when it checks the arguments the
# bundle gives it, so the types they name stay importable here.
from collections.abc import Sequence  # noqa: TC003 -- read at runtime, as above
from typing import TYPE_CHECKING, Final, final

if TYPE_CHECKING:
    from xtr_http_kernel import ResponseEvent

__all__ = ["ReferrerPolicyListener"]

_HEADER: Final = "Referrer-Policy"


@final
class ReferrerPolicyListener:
    """Sends the ``Referrer-Policy`` header on every response.

    A page's URL can carry what no other site should see — a reset token, a
    search. The policy says how much of it the browser reveals to the sites
    the page links to or loads from. Several policies are listed in order of
    preference: a browser not knowing the last one uses the one before. A
    response already carrying the header keeps its own.
    """

    __slots__ = ("_value",)

    def __init__(self, policies: Sequence[str]) -> None:
        """Send ``policies``, the preferred one last."""
        self._value = ", ".join(policies)

    def on_response(self, event: ResponseEvent) -> None:
        """Send the policies, unless the response states its own."""
        if _HEADER not in event.headers:
            event.headers[_HEADER] = self._value
