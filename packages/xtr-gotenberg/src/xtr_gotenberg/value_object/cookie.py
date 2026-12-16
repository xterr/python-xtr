"""A cookie Chromium sets before it loads a page."""

from __future__ import annotations

from dataclasses import KW_ONLY, dataclass, field
from typing import TYPE_CHECKING, final

from xtr_gotenberg.enumeration import CookieSameSite
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

if TYPE_CHECKING:
    from .json_value import JsonValue

__all__ = ["Cookie"]


@final
@dataclass(frozen=True, slots=True)
class Cookie:
    """A cookie Chromium puts in its jar before it loads a page.

    The page, and every request it makes to the cookie's domain, then carries it: how a page
    behind a login is printed with the session of the user asking for it.
    """

    name: str
    # A session's value, often a credential, so kept out of the repr.
    value: str = field(repr=False)
    domain: str
    _: KW_ONLY
    path: str | None = None
    secure: bool = False
    http_only: bool = False
    same_site: CookieSameSite | None = None

    def __post_init__(self) -> None:
        """Refuse what Gotenberg refuses: a cookie without a name, a value or a domain.

        The message names the blank parts and never shows the value, which is often a secret.
        """
        parts = {"name": self.name, "value": self.value, "domain": self.domain}
        blank = [part for part, text in parts.items() if not text.strip()]
        if blank:
            raise InvalidBuilderConfigurationError(
                f"A cookie needs a name, a value and a domain; blank: {', '.join(blank)}"
            )

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of the ``cookies`` form field setting this cookie."""
        item: dict[str, JsonValue] = {
            "name": self.name,
            "value": self.value,
            "domain": self.domain,
            "secure": self.secure,
            "httpOnly": self.http_only,
        }
        if self.path is not None:
            item["path"] = self.path
        if self.same_site is not None:
            item["sameSite"] = self.same_site.value
        return item
