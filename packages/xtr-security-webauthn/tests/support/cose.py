"""COSE public keys written from ``cryptography`` keys, as an authenticator stores them."""

from __future__ import annotations

from cryptography.hazmat.primitives.asymmetric import ec, ed25519, rsa
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from tests.support.cbor import encode

__all__ = ["cose_key"]

_ES256 = -7
_EDDSA = -8
_RS256 = -257


def cose_key(
    public_key: ec.EllipticCurvePublicKey | ed25519.Ed25519PublicKey | rsa.RSAPublicKey,
) -> bytes:
    """Return ``public_key`` as the CBOR-encoded COSE key a credential's public key is.

    A P-256 key is ES256 (EC2, curve 1), an Ed25519 key EdDSA (OKP, curve 6),
    an RSA key RS256.
    """
    if isinstance(public_key, ec.EllipticCurvePublicKey):
        numbers = public_key.public_numbers()
        return encode(
            {
                1: 2,
                3: _ES256,
                -1: 1,
                -2: numbers.x.to_bytes(32, "big"),
                -3: numbers.y.to_bytes(32, "big"),
            }
        )
    if isinstance(public_key, ed25519.Ed25519PublicKey):
        raw = public_key.public_bytes(Encoding.Raw, PublicFormat.Raw)
        return encode({1: 1, 3: _EDDSA, -1: 6, -2: raw})
    numbers = public_key.public_numbers()
    modulus = numbers.n.to_bytes((numbers.n.bit_length() + 7) // 8, "big")
    exponent = numbers.e.to_bytes((numbers.e.bit_length() + 7) // 8, "big")
    return encode({1: 3, 3: _RS256, -1: modulus, -2: exponent})
