"""The digest a credential id is found by, and a challenge is remembered as."""

from __future__ import annotations

from xtr_security_webauthn._digest import digest


def test_it_is_the_sha256_of_the_value_written_as_unpadded_base64url() -> None:
    assert digest(b"abc") == "ungWv48Bz-pBQUDeXa4iI7ADYaOWF3qctBD_YfIAFa0"


def test_it_always_has_forty_three_characters() -> None:
    assert {len(digest(bytes(length))) for length in (0, 16, 1023)} == {43}
