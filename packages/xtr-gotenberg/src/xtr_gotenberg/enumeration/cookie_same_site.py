"""When Chromium sends a cookie with a request another site starts."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["CookieSameSite"]


@unique
class CookieSameSite(StrEnum):
    """When Chromium sends a cookie with a request another site starts: its SameSite policy."""

    STRICT = "Strict"
    LAX = "Lax"
    NONE = "None"
