"""Configuration of which pages other sites may frame."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Final, Literal

from xtr_csp.exception import InvalidConfigurationError

__all__ = ["ClickjackingConfig"]

_SETTING: Final = "clickjacking.paths"
_OPTIONS: Final = frozenset({"DENY", "SAMEORIGIN", "ALLOW"})


def _no_paths() -> dict[str, Literal["DENY", "SAMEORIGIN", "ALLOW"]]:
    return {}


@dataclass(frozen=True, slots=True)
class ClickjackingConfig:
    """Which pages other sites may show in a frame, by path.

    A page framed by another site can be overlaid with that site's own
    content, tricking a user into clicking what they cannot see. Each path
    pattern — a regular expression searched in the request's path — maps to
    the ``X-Frame-Options`` a page under it is sent; the first pattern
    matching wins:

    ```python
    ClickjackingConfig(paths={"^/embed/": "ALLOW", "^/": "DENY"})
    ```

    ``DENY`` refuses every frame, ``SAMEORIGIN`` allows only the
    application's own pages to frame it, and ``ALLOW`` sends no header, so
    any site may. With no path, no page is sent the header.

    Attributes:
        paths: Each path pattern, mapped to what a page under it allows.
    """

    paths: Mapping[str, Literal["DENY", "SAMEORIGIN", "ALLOW"]] = field(default_factory=_no_paths)

    def __post_init__(self) -> None:
        """Refuse a pattern that is not a regular expression, or an option the header lacks.

        Raises:
            InvalidConfigurationError: Naming the pattern or the option.
        """
        for pattern, option in self.paths.items():
            try:
                _ = re.compile(pattern)
            except re.error as error:
                raise InvalidConfigurationError(
                    _SETTING, f"{pattern!r} is not a regular expression: {error}"
                ) from error
            if option not in _OPTIONS:
                raise InvalidConfigurationError(
                    _SETTING, f"{option!r} is none of DENY, SAMEORIGIN and ALLOW"
                )
