"""Backslash escapes in the C style, as gettext files write them."""

from __future__ import annotations

import re

__all__ = ["strip_c_slashes"]

# An octal escape takes up to three digits and a hexadecimal one up to two; any other escaped
# byte stands for itself.
_ESCAPE = re.compile(rb"\\(?:([0-7]{1,3})|x([0-9A-Fa-f]{1,2})|(.))", re.DOTALL)

_NAMED = {b"n": b"\n", b"t": b"\t", b"r": b"\r", b"a": b"\a", b"v": b"\v", b"b": b"\b", b"f": b"\f"}


def _unescape(match: re.Match[bytes]) -> bytes:
    octal, hexadecimal, other = match.groups()
    if octal is not None:
        # Three octal digits reach past a byte; only the low eight bits are kept.
        return bytes((int(octal, 8) & 0xFF,))
    if hexadecimal is not None:
        return bytes((int(hexadecimal, 16),))
    return _NAMED.get(other, other)


def strip_c_slashes(data: bytes) -> bytes:
    r"""Return ``data`` with every backslash escape replaced by the byte it stands for.

    The escapes work on bytes, not characters: ``\303\251`` is the two UTF-8 bytes of one
    accented letter, so the caller decodes the result. A backslash ending ``data`` is kept.
    """
    return _ESCAPE.sub(_unescape, data)
