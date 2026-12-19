"""Responses say which browser features their page, and the pages it frames, may use."""

from __future__ import annotations

# The container reads the constructor's annotations when it checks the arguments the
# bundle gives it, so the types they name stay importable here.
from collections.abc import Mapping, Sequence  # noqa: TC003 -- read at runtime, as above
from typing import TYPE_CHECKING, Final, final

if TYPE_CHECKING:
    from xtr_http_kernel import ResponseEvent

__all__ = ["PermissionsPolicyListener"]

_HEADER: Final = "Permissions-Policy"
_EVERY_ORIGIN: Final = "*"
# Allowlist members written as tokens; every other member is an origin, written quoted.
_TOKENS: Final = frozenset({"self", "src"})


@final
class PermissionsPolicyListener:
    """Sends the ``Permissions-Policy`` header on every response.

    A page that never uses the camera has no reason to let a script it loads,
    or a page it frames, ask for it. Each feature maps to the origins allowed
    it: none — ``camera=()`` — keeps it from everyone, ``self`` allows the
    page's own origin, an origin allows that origin's frames too, and ``*``
    allows every origin. A response already carrying the header keeps its own.
    """

    __slots__ = ("_value",)

    def __init__(self, policies: Mapping[str, Sequence[str]]) -> None:
        """Send ``policies``: each feature mapped to the origins allowed it."""
        self._value = ", ".join(
            f"{feature}={_allowlist(origins)}" for feature, origins in policies.items()
        )

    def on_response(self, event: ResponseEvent) -> None:
        """Send the policies, unless the response states its own."""
        if _HEADER not in event.headers:
            event.headers[_HEADER] = self._value


def _allowlist(origins: Sequence[str]) -> str:
    if tuple(origins) == (_EVERY_ORIGIN,):
        return _EVERY_ORIGIN
    members = (origin if origin in _TOKENS else f'"{origin}"' for origin in origins)
    return f"({' '.join(members)})"
