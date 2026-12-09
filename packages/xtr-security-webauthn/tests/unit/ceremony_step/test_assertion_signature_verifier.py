"""The one check of an assertion's signature: false on anything malformed, never an error."""

from __future__ import annotations

import secrets

import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, ed25519
from xtr_security_core.exception import AuthenticationError

from tests.support.cbor import encode
from tests.support.cose import cose_key
from xtr_security_webauthn.ceremony_step._assertion_signature_verifier import (
    AssertionSignatureVerifier,
)

_DATA = b"authenticator data || client data hash"


def _p256() -> tuple[ec.EllipticCurvePrivateKey, bytes]:
    key = ec.generate_private_key(ec.SECP256R1())
    return key, cose_key(key.public_key())


def test_a_valid_signature_verifies() -> None:
    key, public_key = _p256()

    signature = key.sign(_DATA, ec.ECDSA(hashes.SHA256()))

    assert AssertionSignatureVerifier().verify(public_key, _DATA, signature)


def _garbage(key: ec.EllipticCurvePrivateKey) -> list[bytes]:
    valid = key.sign(_DATA, ec.ECDSA(hashes.SHA256()))
    return [
        secrets.token_bytes(64),
        b"",
        valid[:-5],
        valid + b"\x00",
        ed25519.Ed25519PrivateKey.generate().sign(_DATA)[:63],
        ec.generate_private_key(ec.SECP384R1()).sign(_DATA, ec.ECDSA(hashes.SHA384())),
        ed25519.Ed25519PrivateKey.generate().sign(_DATA),
        key.sign(b"other data", ec.ECDSA(hashes.SHA256())),
    ]


@pytest.mark.parametrize(
    "index",
    range(8),
    ids=[
        "random",
        "empty",
        "truncated-der",
        "der-with-trailing-bytes",
        "wrong-length-ed25519",
        "another-curve",
        "another-algorithm",
        "other-data",
    ],
)
def test_a_malformed_or_wrong_signature_answers_false_and_raises_nothing(index: int) -> None:
    key, public_key = _p256()

    assert not AssertionSignatureVerifier().verify(public_key, _DATA, _garbage(key)[index])


def test_a_wrong_length_ed25519_signature_against_an_ed25519_key_answers_false() -> None:
    key = ed25519.Ed25519PrivateKey.generate()

    signature = key.sign(_DATA)[:63]

    assert not AssertionSignatureVerifier().verify(cose_key(key.public_key()), _DATA, signature)


@pytest.mark.parametrize(
    "public_key",
    [b"\x00", encode({1: 2, 3: -999, -1: 1}), encode({1: 2, 3: -7, -1: 1})],
    ids=["not-a-key", "unsupported-algorithm", "missing-coordinates"],
)
def test_a_key_it_cannot_use_is_the_generic_authentication_error(public_key: bytes) -> None:
    with pytest.raises(AuthenticationError):
        _ = AssertionSignatureVerifier().verify(public_key, _DATA, b"0")
