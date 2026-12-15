"""The cookies Chromium sets before it loads the page."""

from __future__ import annotations

from abc import ABC
from typing import TYPE_CHECKING, Final, Self

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import configuration_node, normalize_payload
from xtr_gotenberg.value_object import Cookie

if TYPE_CHECKING:
    from collections.abc import Iterator

__all__ = ["CookieBehavior"]

_COOKIES: Final = "cookies"


class CookieBehavior(BuilderInterface, ABC):
    """Cookies put in Chromium's jar before the page loads, sent as the ``cookies`` JSON array.

    The page, and every request it makes to a cookie's domain, carries the cookie: how a page
    behind a login is printed with the session of the user asking for it.
    """

    @configuration_node
    def cookies(self, *cookies: Cookie) -> Self:
        """Give the cookies to set, in place of any given before.

        Args:
            *cookies: The cookies. None at all sets none.

        Returns:
            This builder.
        """
        if cookies:
            self.get_body_bag().set(_COOKIES, cookies)
        else:
            self.get_body_bag().unset(_COOKIES)
        return self

    @normalize_payload(_COOKIES)
    def _normalize_cookies(
        self, field: str, cookies: tuple[Cookie, ...]
    ) -> Iterator[tuple[str, object]]:
        """Send the cookies as one JSON array, each as the item Gotenberg reads."""
        yield field, [cookie.to_json() for cookie in cookies]
