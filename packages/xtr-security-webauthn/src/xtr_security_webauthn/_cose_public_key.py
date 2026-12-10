"""A new credential's COSE key, built as the key its algorithm names, or refused."""

from __future__ import annotations

from types import MappingProxyType
from typing import TYPE_CHECKING, Final

from cryptography.hazmat.primitives.asymmetric import ec, ed448, ed25519, rsa

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from cryptography.hazmat.primitives.asymmetric.types import PublicKeyTypes

__all__ = ["BUILDABLE_ALGORITHMS", "cose_public_key"]

_OKP: Final = 1
_EC2: Final = 2
_RSA: Final = 3
_NO_CURVE: Final = 0
_ED25519: Final = 6

_SHAPES: Final[Mapping[int, tuple[int, int]]] = MappingProxyType(
    {
        -7: (_EC2, 1),
        -9: (_EC2, 1),
        -35: (_EC2, 2),
        -51: (_EC2, 2),
        -36: (_EC2, 3),
        -52: (_EC2, 3),
        -47: (_EC2, 8),
        -8: (_OKP, _ED25519),
        -19: (_OKP, _ED25519),
        -53: (_OKP, 7),
        -257: (_RSA, _NO_CURVE),
        -37: (_RSA, _NO_CURVE),
    }
)
"""Each algorithm a key is built for, with the key type and the curve its key must name.

RSA over SHA-1 (``RS1``) is left out, as a SHA-1 signature is in a trust path: a
key of it is refused at registration, and a profile cannot offer it.
"""

BUILDABLE_ALGORITHMS: Final = frozenset(_SHAPES)
"""The COSE algorithms a new credential's key is built for, and so may be offered."""

_CURVES: Final[Mapping[int, tuple[ec.EllipticCurve, int]]] = MappingProxyType(
    {
        1: (ec.SECP256R1(), 32),
        2: (ec.SECP384R1(), 48),
        3: (ec.SECP521R1(), 66),
        8: (ec.SECP256K1(), 32),
    }
)
"""Each COSE elliptic curve, and how many bytes each of its coordinates has."""


def cose_public_key(cose: Mapping[object, object]) -> PublicKeyTypes:
    """Return the public key ``cose`` describes, built as its algorithm's key.

    A registration stores the key its authenticator sent, and every sign-in is
    checked against it; a key whose parameters disagree — an EC2 key naming an
    Ed25519 algorithm, a P-256 algorithm on another curve — or a point that is
    not on its curve would be stored and fail only later, or be read otherwise
    than it was meant. Building it now is what proves it is a key at all.

    Raises:
        AuthenticatorResponseVerificationError: When the key names no
            algorithm the package builds a key of, its type or curve is not
            its algorithm's, a parameter is missing or of the wrong size, or
            the key is no valid one.
    """
    algorithm = _integer(cose.get(3))
    shape = None if algorithm is None else _SHAPES.get(algorithm)
    if shape is None:
        raise AuthenticatorResponseVerificationError(
            "The new key names an algorithm the package builds no key of."
        )
    key_type, curve = shape
    if _integer(cose.get(1)) != key_type or (
        curve != _NO_CURVE and _integer(cose.get(-1)) != curve
    ):
        raise AuthenticatorResponseVerificationError(
            "The new key's type or curve is not its algorithm's."
        )
    try:
        return _built(key_type, curve, cose)
    except ValueError as error:
        raise AuthenticatorResponseVerificationError(
            "The new key is no valid key of its algorithm."
        ) from error


def _built(key_type: int, curve: int, cose: Mapping[object, object]) -> PublicKeyTypes:
    """Return the key of ``key_type`` on ``curve`` that ``cose`` holds.

    Raises:
        ValueError: When a parameter is missing or of the wrong size, or the
            key is no valid one: a point off its curve, an exponent too small.
    """
    if key_type == _EC2:
        shape, size = _CURVES[curve]
        x, y = _octets(cose, -2, size), _octets(cose, -3, size)
        point = ec.EllipticCurvePublicNumbers(int.from_bytes(x), int.from_bytes(y), shape)
        return point.public_key()
    if key_type == _OKP:
        x = _octets(cose, -2)
        if curve == _ED25519:
            return ed25519.Ed25519PublicKey.from_public_bytes(x)
        return ed448.Ed448PublicKey.from_public_bytes(x)
    modulus, exponent = _octets(cose, -1), _octets(cose, -2)
    return rsa.RSAPublicNumbers(int.from_bytes(exponent), int.from_bytes(modulus)).public_key()


def _octets(cose: Mapping[object, object], label: int, size: int | None = None) -> bytes:
    """Return the byte string parameter ``label``, ``size`` bytes long when one is given.

    Raises:
        ValueError: When it is missing, no byte string, or of another size.
    """
    value = cose.get(label)
    if not isinstance(value, bytes) or (size is not None and len(value) != size):
        raise ValueError(f"The COSE parameter {label} is missing or of the wrong size.")
    return value


def _integer(value: object) -> int | None:
    """Return ``value`` when it is an integer, a boolean not counted; otherwise ``None``."""
    return value if isinstance(value, int) and not isinstance(value, bool) else None
