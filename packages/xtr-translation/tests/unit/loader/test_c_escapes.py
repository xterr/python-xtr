"""Backslash escapes in the C style."""

from __future__ import annotations

import pytest

from xtr_translation.loader._c_escapes import strip_c_slashes


@pytest.mark.parametrize(
    ("escaped", "expected"),
    [
        (rb"\n\t\r\a\v\b\f", b"\n\t\r\a\v\b\f"),
        (rb"\"\\\q", b'"\\q'),
        (rb"\101\0\7", b"A\0\7"),
        (rb"\1011", b"A1"),
        (rb"\777", b"\xff"),
        (rb"\x41\x4G\xZ", b"A\x04GxZ"),
        (b"end\\", b"end\\"),
    ],
)
def test_escapes_are_replaced_by_the_bytes_they_stand_for(escaped: bytes, expected: bytes) -> None:
    assert strip_c_slashes(escaped) == expected
