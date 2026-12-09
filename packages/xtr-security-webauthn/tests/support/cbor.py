"""A canonical CBOR writer, enough to build what an authenticator would send.

Tests build attestation objects, authenticator extensions and COSE keys the way
an authenticator writes them, without asking the library under test to write
what it then reads. Only the types WebAuthn's structures hold are written:
integers, byte and text strings, arrays, maps and booleans. Map keys are sorted
the CTAP2 canonical way — shorter encodings first, then bytewise — so one value
always encodes to one byte string.
"""

from __future__ import annotations

import struct
from collections.abc import Mapping, Sequence
from typing import cast

__all__ = ["encode"]

_MAJOR_UNSIGNED = 0
_MAJOR_NEGATIVE = 1
_MAJOR_BYTES = 2
_MAJOR_TEXT = 3
_MAJOR_ARRAY = 4
_MAJOR_MAP = 5


def encode(value: object) -> bytes:
    """Return the canonical CBOR encoding of ``value``."""
    if isinstance(value, bool):
        return b"\xf5" if value else b"\xf4"
    if isinstance(value, int):
        return _head(_MAJOR_UNSIGNED, value) if value >= 0 else _head(_MAJOR_NEGATIVE, -1 - value)
    if isinstance(value, bytes | str):
        raw = value.encode() if isinstance(value, str) else value
        major = _MAJOR_TEXT if isinstance(value, str) else _MAJOR_BYTES
        return _head(major, len(raw)) + raw
    if isinstance(value, Mapping):
        members = cast("Mapping[object, object]", value)
        entries = sorted(
            ((encode(key), encode(item)) for key, item in members.items()),
            key=lambda entry: (len(entry[0]), entry[0]),
        )
        return _head(_MAJOR_MAP, len(entries)) + b"".join(key + item for key, item in entries)
    if isinstance(value, Sequence):
        items = [encode(item) for item in value]
        return _head(_MAJOR_ARRAY, len(items)) + b"".join(items)
    message = f"CBOR here writes no {type(value).__name__}."
    raise TypeError(message)


def _head(major: int, argument: int) -> bytes:
    """Return the initial bytes of an item: its major type and its argument."""
    if argument < 24:
        return bytes([major << 5 | argument])
    for additional, layout in ((24, ">B"), (25, ">H"), (26, ">I"), (27, ">Q")):
        try:
            return bytes([major << 5 | additional]) + struct.pack(layout, argument)
        except struct.error:
            continue
    message = f"{argument} is too large for a CBOR head."
    raise ValueError(message)
