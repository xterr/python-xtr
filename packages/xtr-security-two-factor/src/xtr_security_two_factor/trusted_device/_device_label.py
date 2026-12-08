"""What a user is shown for a browser they trusted: its kind and its system, from its user agent."""

from __future__ import annotations

from typing import Final

__all__ = ["device_label"]

#: The browsers told apart, each by what its user agent carries — the ones
#: built on another first, since they carry its name too.
_BROWSERS: Final = (
    ("Edg/", "Edge"),
    ("OPR/", "Opera"),
    ("Firefox/", "Firefox"),
    ("Chrome/", "Chrome"),
    ("Safari/", "Safari"),
)

#: The systems told apart, the mobile ones first: they carry a desktop's name too.
_SYSTEMS: Final = (
    ("Android", "Android"),
    ("iPhone", "iOS"),
    ("iPad", "iPadOS"),
    ("Windows", "Windows"),
    ("Mac OS X", "macOS"),
    ("CrOS", "ChromeOS"),
    ("Linux", "Linux"),
)

#: How long a label of a user agent neither list knows may be.
_LONGEST: Final = 64


def device_label(user_agent: str) -> str | None:
    """Return a short name for the browser ``user_agent`` describes, or ``None`` for none.

    ``Firefox on macOS`` for one both lists know; the user agent itself,
    shortened, for one they do not — a user still tells their browsers apart
    by it.
    """
    stripped = user_agent.strip()
    if stripped == "":
        return None
    browser = next((name for mark, name in _BROWSERS if mark in stripped), None)
    system = next((name for mark, name in _SYSTEMS if mark in stripped), None)
    if browser is not None and system is not None:
        return f"{browser} on {system}"
    return browser or system or stripped[:_LONGEST]
