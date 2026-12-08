"""Reading base64url text as the bytes it stands for, refusing any other alphabet first."""

from __future__ import annotations

import base64

import pytest

from xtr_security_two_factor._base64url import decoded_base64url


@pytest.mark.parametrize("raw", [b"", b"\x00", b"\xfb\xff", b"\xfa\xfb\xfc", bytes(range(32))])
def test_unpadded_base64url_reads_back_as_its_bytes(raw: bytes) -> None:
    text = base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")

    assert decoded_base64url(text) == (raw if text else None)


def test_padded_base64url_reads_back_as_its_bytes() -> None:
    assert decoded_base64url("AAA=") == b"\x00\x00"


@pytest.mark.parametrize(
    "text",
    ["", "AA+A", "AA/A", "AA A", "A=AA", "AAAA===", "\u00e9AAA", "AA\nA", "AA.A"],
    ids=[
        "empty",
        "plus",
        "slash",
        "space",
        "padding-inside",
        "too-much-padding",
        "not-ascii",
        "line-break",
        "dot",
    ],
)
def test_text_outside_the_alphabet_is_refused_before_it_is_decoded(text: str) -> None:
    assert decoded_base64url(text) is None


def test_text_of_an_impossible_length_is_refused() -> None:
    assert decoded_base64url("A") is None
