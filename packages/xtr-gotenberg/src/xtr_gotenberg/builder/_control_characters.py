"""The characters no HTTP header can carry, which a setter writing one refuses as it is given."""

from __future__ import annotations

from typing import Final

__all__ = ["control_characters"]

_DEL: Final = "\x7f"


def control_characters(text: str) -> list[str]:
    """Return each C0 control character, and DEL, that ``text`` holds: once each, in order.

    A line break would end the header carrying the text and let the rest write headers of
    its own; the HTTP client refuses every one of them, but only as the request is sent.
    """
    return [character for character in dict.fromkeys(text) if character < " " or character == _DEL]
