"""A credential id or a user handle as a log may show it."""

from __future__ import annotations

from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn._masked import masked


def test_it_shows_the_first_six_base64url_characters_and_the_length() -> None:
    assert masked(bytes(range(32))) == "AAECAw...(32 bytes)"


def test_it_never_shows_the_whole_value() -> None:
    value = bytes(range(100, 116))

    assert base64url(value) not in masked(value)
    assert masked(value).startswith("ZGVmZ2")


def test_a_short_value_shows_what_it_has() -> None:
    assert masked(b"\x01") == "AQ...(1 bytes)"
