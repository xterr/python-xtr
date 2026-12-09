"""The key an id the store lacks is checked against, so every rejection does the same work."""

from __future__ import annotations

from xtr_security_webauthn import _fido2
from xtr_security_webauthn._dummy_key import dummy_public_key


def test_it_is_an_es256_key() -> None:
    assert _fido2.public_key_algorithm(dummy_public_key()) == -7


def test_it_is_made_once_per_process() -> None:
    assert dummy_public_key() is dummy_public_key()


def test_no_signature_verifies_against_it() -> None:
    signature = bytes.fromhex("3006020101020101")

    assert not _fido2.verify_signature(dummy_public_key(), b"signed data", signature)
