"""The test COSE writer lays a key out as WebAuthn stores one."""

from __future__ import annotations

from cryptography.hazmat.primitives.asymmetric import ec, ed25519, rsa

from tests.support.cose import cose_key

#: The generator point of P-256, the public key of the private value 1.
_GENERATOR_X = "6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296"
_GENERATOR_Y = "4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5"


def test_a_p256_key_is_an_es256_ec2_key() -> None:
    public_key = ec.derive_private_key(1, ec.SECP256R1()).public_key()

    expected = f"a5010203262001215820{_GENERATOR_X}225820{_GENERATOR_Y}"

    assert cose_key(public_key).hex() == expected


def test_an_ed25519_key_is_an_eddsa_okp_key() -> None:
    public_key = ed25519.Ed25519PrivateKey.from_private_bytes(bytes(32)).public_key()

    encoded = cose_key(public_key)

    assert encoded.startswith(bytes.fromhex("a4010103272006215820"))
    assert len(encoded) == 10 + 32


def test_an_rsa_key_is_an_rs256_key() -> None:
    public_key = rsa.generate_private_key(public_exponent=65537, key_size=2048).public_key()

    encoded = cose_key(public_key)

    assert encoded.startswith(bytes.fromhex("a401030339010020590100"))
    assert encoded.endswith(bytes.fromhex("2143010001"))
