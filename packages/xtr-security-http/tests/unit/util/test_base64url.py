"""Base64url text written without padding, and read back strictly."""

from __future__ import annotations

import base64

import pytest

from xtr_security_http.util import base64url, decoded_base64url


def test_it_writes_bytes_without_padding() -> None:
    assert base64url(b"\xfb\xff") == "-_8"


def test_it_writes_nothing_for_no_bytes() -> None:
    assert base64url(b"") == ""


def test_it_reads_unpadded_and_padded_text_alike() -> None:
    assert decoded_base64url("-_8") == b"\xfb\xff"
    assert decoded_base64url("-_8=") == b"\xfb\xff"


@pytest.mark.parametrize("raw", [b"\x00", b"\xfb\xff", b"\xfa\xfb\xfc", bytes(range(32))])
def test_what_it_writes_reads_back(raw: bytes) -> None:
    assert decoded_base64url(base64url(raw)) == raw


@pytest.mark.parametrize("raw", [b"", b"\x00", b"\xfb\xff", b"\xfa\xfb\xfc", bytes(range(32))])
def test_unpadded_base64url_of_bytes_reads_back_as_them(raw: bytes) -> None:
    text = base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")

    assert decoded_base64url(text) == (raw if text else None)


@pytest.mark.parametrize(
    "text",
    [
        "",
        "AA+A",
        "AA/A",
        "AA A",
        "A=AA",
        "AAAA===",
        "\u00e9AAA",
        "AA\nA",
        "AA.A",
        "+/8",
        "ab cd",
        "a=b",
        "abcde",
        "===",
    ],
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
        "plain-base64-pair",
        "space-inside",
        "padding-at-the-front",
        "no-length-an-encoding-has",
        "only-padding",
    ],
)
def test_text_outside_the_alphabet_or_of_no_length_an_encoding_has_is_none(text: str) -> None:
    assert decoded_base64url(text) is None


@pytest.mark.parametrize(
    "text",
    ["AA=", "AAAA==", "AB"],
    ids=["padding-without-a-quantum", "padding-past-a-quantum", "pad-bits-not-zero"],
)
def test_text_that_is_not_canonical_base64url_is_none(text: str) -> None:
    assert decoded_base64url(text) is None


def test_the_canonical_encoding_of_one_byte_reads_padded_and_not() -> None:
    assert decoded_base64url("AA") == b"\x00"
    assert decoded_base64url("AA==") == b"\x00"
