"""Base64url text read strictly, and written without padding as WebAuthn's JSON writes it."""

from __future__ import annotations

import pytest

from xtr_security_webauthn._base64url import base64url, decoded_base64url


def test_it_writes_bytes_without_padding() -> None:
    assert base64url(b"\xfb\xff") == "-_8"


def test_it_writes_nothing_for_no_bytes() -> None:
    assert base64url(b"") == ""


def test_it_reads_unpadded_and_padded_text_alike() -> None:
    assert decoded_base64url("-_8") == b"\xfb\xff"
    assert decoded_base64url("-_8=") == b"\xfb\xff"


@pytest.mark.parametrize("text", ["", "+/8", "ab cd", "a=b", "abcde", "==="])
def test_text_outside_the_alphabet_or_of_no_length_an_encoding_has_is_none(text: str) -> None:
    assert decoded_base64url(text) is None


def test_what_it_writes_reads_back() -> None:
    data = bytes(range(256))

    assert decoded_base64url(base64url(data)) == data
