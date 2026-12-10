"""A new credential's COSE key, built as the key its algorithm names, or refused."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from cryptography.hazmat.primitives.asymmetric import ec, ed25519, rsa
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from xtr_security_webauthn._cose_public_key import BUILDABLE_ALGORITHMS, cose_public_key
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError

if TYPE_CHECKING:
    from collections.abc import Callable

type CoseKey = dict[object, object]


def _p256() -> CoseKey:
    numbers = ec.generate_private_key(ec.SECP256R1()).public_key().public_numbers()
    return {
        1: 2,
        3: -7,
        -1: 1,
        -2: numbers.x.to_bytes(32, "big"),
        -3: numbers.y.to_bytes(32, "big"),
    }


def _p384() -> CoseKey:
    numbers = ec.generate_private_key(ec.SECP384R1()).public_key().public_numbers()
    return {
        1: 2,
        3: -35,
        -1: 2,
        -2: numbers.x.to_bytes(48, "big"),
        -3: numbers.y.to_bytes(48, "big"),
    }


def _ed25519() -> CoseKey:
    raw = (
        ed25519.Ed25519PrivateKey.generate()
        .public_key()
        .public_bytes(Encoding.Raw, PublicFormat.Raw)
    )
    return {1: 1, 3: -8, -1: 6, -2: raw}


def _rsa() -> CoseKey:
    numbers = rsa.generate_private_key(65537, 2048).public_key().public_numbers()
    return {1: 3, 3: -257, -1: numbers.n.to_bytes(256, "big"), -2: numbers.e.to_bytes(3, "big")}


def _with(make: Callable[[], CoseKey], **changes: object) -> CoseKey:
    key = make()
    for label, value in changes.items():
        number = int(label.removeprefix("m"))
        parameter = -number if label.startswith("m") else number
        if value is None:
            del key[parameter]
        else:
            key[parameter] = value
    return key


def _off_curve() -> CoseKey:
    key = _p256()
    key[-3] = key[-2]
    return key


@pytest.mark.parametrize(
    ("make", "kind"),
    [
        (_p256, ec.EllipticCurvePublicKey),
        (_p384, ec.EllipticCurvePublicKey),
        (_ed25519, ed25519.Ed25519PublicKey),
        (_rsa, rsa.RSAPublicKey),
    ],
    ids=["es256", "es384", "eddsa", "rs256"],
)
def test_a_key_of_each_algorithm_is_built(make: Callable[[], CoseKey], kind: type) -> None:
    assert isinstance(cose_public_key(make()), kind)


@pytest.mark.parametrize(
    "key",
    [
        _off_curve(),
        _with(_p256, m3=None),
        _with(_p256, m2=b"\x01" * 31),
        _with(_p256, m1=None),
        _with(_ed25519, m2=b"\x01" * 31),
        _with(_rsa, m2=None),
        _with(_rsa, m2=b"\x02"),
    ],
    ids=[
        "off-curve",
        "no-y",
        "short-x",
        "no-curve",
        "short-ed25519",
        "no-exponent",
        "even-exponent",
    ],
)
def test_a_key_that_is_no_valid_key_of_its_algorithm_is_refused(key: CoseKey) -> None:
    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = cose_public_key(key)


@pytest.mark.parametrize(
    "key",
    [
        _with(_p256, **{"1": 1}),
        _with(_p256, m1=2),
        _with(_ed25519, m1=1),
        _with(_ed25519, **{"1": 2}),
        _with(_rsa, **{"1": 2}),
        _with(_p256, **{"1": True}),
    ],
    ids=["ec-as-okp", "p256-on-p384", "ed25519-on-p256", "okp-as-ec", "rsa-as-ec", "kty-true"],
)
def test_a_key_whose_type_or_curve_is_not_its_algorithms_is_refused(key: CoseKey) -> None:
    with pytest.raises(AuthenticatorResponseVerificationError, match="type or curve"):
        _ = cose_public_key(key)


@pytest.mark.parametrize(
    "key",
    [
        _with(_p256, **{"3": -999}),
        _with(_p256, **{"3": None}),
        _with(_p256, **{"3": "ES256"}),
        _with(_rsa, **{"3": -65535}),
    ],
    ids=["unknown", "none", "text", "rsa-sha1"],
)
def test_a_key_naming_no_algorithm_the_package_builds_is_refused(key: CoseKey) -> None:
    with pytest.raises(AuthenticatorResponseVerificationError, match="algorithm"):
        _ = cose_public_key(key)


def test_the_algorithms_a_key_is_built_for_are_named() -> None:
    assert {-7, -8, -35, -36, -257, -37} <= BUILDABLE_ALGORITHMS
    assert -65535 not in BUILDABLE_ALGORITHMS
