"""The rules of a firewall a second step runs on, matched against a request."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from xtr_http_foundation import PathRequestMatcher
from xtr_security_http.access_map import AccessMap

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["RULES", "an_access_map"]

#: The rules of a firewall a second step runs on, the catch-all last.
RULES: Final[Sequence[tuple[str, str]]] = (
    ("^/login", "PUBLIC_ACCESS"),
    ("^/2fa", "IS_AUTHENTICATED_2FA_IN_PROGRESS"),
    ("^/inbox", "IS_AUTHENTICATED"),
    ("^/admin", "ROLE_ADMIN"),
    ("^/", "IS_AUTHENTICATED_FULLY"),
)


def an_access_map(rules: Sequence[tuple[str, str]] = RULES) -> AccessMap:
    """Return an access map holding ``rules``, each a path pattern and its attribute."""
    access_map = AccessMap()
    for path, attribute in rules:
        access_map.add(PathRequestMatcher(path), attribute)
    return access_map
