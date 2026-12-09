"""python-fido2 read behind one module, everything it hands back the package's own values."""

from __future__ import annotations

import hashlib
import json
import secrets
from typing import cast
from uuid import UUID

import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, ed25519, padding, rsa

from tests.fixtures.attestation_vectors import (
    ANDROID_SAFETYNET,
    APPLE,
    FIDO_U2F,
    NONE,
    PACKED_BASIC,
    TPM,
    RecordedAttestation,
)
from tests.support.cbor import encode
from tests.support.cose import cose_key
from xtr_security_webauthn import _fido2
from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.exception import (
    AttestationStatementError,
    AuthenticatorResponseVerificationError,
    UnsupportedFeatureError,
)

_RP_ID_HASH = hashlib.sha256(b"example.com").digest()
_CHALLENGE = "AAECAwQFBgcICQoLDA0ODw"


def _client_data(**members: object) -> bytes:
    document: dict[str, object] = {
        "type": "webauthn.get",
        "challenge": _CHALLENGE,
        "origin": "https://example.com",
    }
    document.update(members)
    return json.dumps(document).encode()


def _authenticator_data(flags: int, sign_count: int = 0, rest: bytes = b"") -> bytes:
    return _RP_ID_HASH + bytes([flags]) + sign_count.to_bytes(4, "big") + rest


def _self_attestation() -> RecordedAttestation:
    key = ec.generate_private_key(ec.SECP256R1())
    credential = bytes(16) + (16).to_bytes(2, "big") + b"\x01" * 16 + cose_key(key.public_key())
    authenticator_data = _authenticator_data(0x45, rest=credential)
    client_data_hash = hashlib.sha256(_client_data(type="webauthn.create")).digest()
    signature = key.sign(authenticator_data + client_data_hash, ec.ECDSA(hashes.SHA256()))
    return RecordedAttestation(
        fmt="packed",
        statement={"alg": -7, "sig": signature},
        authenticator_data=authenticator_data,
        client_data_hash=client_data_hash,
    )


def test_client_data_is_read_whole() -> None:
    client_data = _client_data(crossOrigin=True, topOrigin="https://top.example")

    data = _fido2.read_client_data(client_data)

    assert data.type == "webauthn.get"
    assert data.challenge == bytes(range(16))
    assert data.origin == "https://example.com"
    assert data.cross_origin is True
    assert data.top_origin == "https://top.example"


def test_client_data_without_cross_origin_or_top_origin_is_same_origin() -> None:
    data = _fido2.read_client_data(_client_data())

    assert data.cross_origin is False
    assert data.top_origin is None


@pytest.mark.parametrize(
    "client_data",
    [
        b"{",
        b"[]",
        json.dumps({"challenge": _CHALLENGE, "origin": "https://example.com"}).encode(),
        _client_data(challenge="AA+B"),
        _client_data(challenge=16),
        _client_data(origin=["https://example.com"]),
        _client_data(crossOrigin="true"),
        _client_data(topOrigin=5),
        _client_data().decode().encode("utf-16"),
    ],
)
def test_client_data_that_is_not_what_webauthn_writes_is_refused(client_data: bytes) -> None:
    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = _fido2.read_client_data(client_data)


@pytest.mark.parametrize(
    ("flags", "present", "verified", "eligible", "backed_up"),
    [
        (0x01, True, False, False, False),
        (0x05, True, True, False, False),
        (0x09, True, False, True, False),
        (0x19, True, False, True, True),
        (0x00, False, False, False, False),
    ],
)
def test_authenticator_data_flags_are_read(
    flags: int, present: bool, verified: bool, eligible: bool, backed_up: bool
) -> None:
    data = _fido2.read_authenticator_data(_authenticator_data(flags, sign_count=7))

    assert (data.user_present, data.user_verified) == (present, verified)
    assert (data.backup_eligible, data.backup_state) == (eligible, backed_up)
    assert data.rp_id_hash == _RP_ID_HASH
    assert data.sign_count == 7
    assert data.attested_credential_data is None
    assert data.extensions is None


def test_attested_credential_data_is_read_with_its_key_as_cose() -> None:
    data = _fido2.read_authenticator_data(PACKED_BASIC.authenticator_data)

    credential = data.attested_credential_data
    assert credential is not None
    assert credential.aaguid == UUID("f8a011f3-8c0a-4d15-8006-17111f9edc7d")
    assert len(credential.credential_id) == 64
    assert _fido2.public_key_algorithm(credential.public_key) == -7


def test_authenticator_extensions_are_read() -> None:
    data = _fido2.read_authenticator_data(
        _authenticator_data(0x81, rest=encode({"credProtect": 2}))
    )

    assert data.extensions == {"credProtect": 2}


@pytest.mark.parametrize(
    "authenticator_data",
    [
        b"",
        _RP_ID_HASH,
        _authenticator_data(0x01) + b"\x00",
        _authenticator_data(0x41, rest=b"\x00" * 17),
        _authenticator_data(0x81, rest=encode({1: 2})),
        _authenticator_data(0x81, rest=encode(5)),
    ],
)
def test_authenticator_data_that_does_not_parse_is_refused(authenticator_data: bytes) -> None:
    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = _fido2.read_authenticator_data(authenticator_data)


def test_an_attestation_object_is_read() -> None:
    attestation = _fido2.read_attestation_object(PACKED_BASIC.attestation_object())

    assert attestation.fmt == "packed"
    assert attestation.authenticator_data.attested_credential_data is not None


def _registration_of(key: dict[int, object]) -> bytes:
    credential = bytes(16) + (16).to_bytes(2, "big") + b"\x01" * 16 + encode(key)
    return encode(
        {"fmt": "none", "attStmt": {}, "authData": _authenticator_data(0x45, rest=credential)}
    )


def _p256_parameters() -> tuple[bytes, bytes]:
    numbers = ec.generate_private_key(ec.SECP256R1()).public_key().public_numbers()
    return numbers.x.to_bytes(32, "big"), numbers.y.to_bytes(32, "big")


def _p256_cose(**changes: object) -> dict[int, object]:
    x, y = _p256_parameters()
    key: dict[int, object] = {1: 2, 3: -7, -1: 1, -2: x, -3: y}
    key.update({int(label.removeprefix("p")): value for label, value in changes.items()})
    return {label: value for label, value in key.items() if value is not None}


@pytest.mark.parametrize(
    "key",
    [_p256_cose(**{"p-3": _p256_parameters()[0]}), _p256_cose(p1=1), _p256_cose(**{"p-3": None})],
    ids=["off-curve", "kty-mismatch", "missing-y"],
)
def test_a_registration_whose_new_key_is_no_valid_key_of_its_algorithm_is_refused(
    key: dict[int, object],
) -> None:
    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = _fido2.read_attestation_object(_registration_of(key))


def test_a_registration_whose_new_key_is_valid_is_read() -> None:
    attestation = _fido2.read_attestation_object(_registration_of(_p256_cose()))

    assert attestation.authenticator_data.attested_credential_data is not None


@pytest.mark.parametrize(
    "attestation_object",
    [
        b"\xff",
        encode([1, 2]),
        encode({"fmt": 1, "attStmt": {}, "authData": NONE.authenticator_data}),
        encode({"fmt": "none", "authData": NONE.authenticator_data}),
    ],
)
def test_an_attestation_object_that_does_not_parse_is_refused(attestation_object: bytes) -> None:
    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = _fido2.read_attestation_object(attestation_object)


@pytest.mark.parametrize(
    ("vector", "attestation_type", "path_length"),
    [
        (NONE, AttestationType.NONE, 0),
        (PACKED_BASIC, AttestationType.BASIC, 1),
        (FIDO_U2F, AttestationType.BASIC, 1),
        (TPM, AttestationType.ATTESTATION_CA, 2),
        (APPLE, AttestationType.ANONYMIZATION_CA, 2),
    ],
    ids=["none", "packed-x5c", "fido-u2f", "tpm", "apple"],
)
def test_every_recorded_format_maps_to_its_type(
    vector: RecordedAttestation, attestation_type: AttestationType, path_length: int
) -> None:
    verified, trust_path = _fido2.verify_attestation(
        vector.attestation_object(), vector.client_data_hash
    )

    assert verified is attestation_type
    assert len(trust_path) == path_length
    assert all(isinstance(certificate, bytes) for certificate in trust_path)


def test_packed_self_attestation_maps_to_self() -> None:
    vector = _self_attestation()

    verified, trust_path = _fido2.verify_attestation(
        vector.attestation_object(), vector.client_data_hash
    )

    assert verified is AttestationType.SELF
    assert trust_path == ()


def test_android_safetynet_is_refused_though_its_statement_verifies() -> None:
    with pytest.raises(UnsupportedFeatureError, match="android-safetynet"):
        _ = _fido2.verify_attestation(
            ANDROID_SAFETYNET.attestation_object(), ANDROID_SAFETYNET.client_data_hash
        )


def test_a_format_without_a_verifier_is_refused() -> None:
    attestation_object = encode(
        {"fmt": "android-key", "attStmt": {}, "authData": NONE.authenticator_data}
    )

    with pytest.raises(UnsupportedFeatureError, match="android-key"):
        _ = _fido2.verify_attestation(attestation_object, NONE.client_data_hash)


def test_a_statement_signed_over_other_client_data_is_refused() -> None:
    with pytest.raises(AttestationStatementError):
        _ = _fido2.verify_attestation(PACKED_BASIC.attestation_object(), bytes(32))


def test_a_statement_with_a_signature_changed_is_refused() -> None:
    statement = dict(PACKED_BASIC.statement, sig=b"a" * 71)
    attestation_object = encode(
        {"fmt": "packed", "attStmt": statement, "authData": PACKED_BASIC.authenticator_data}
    )

    with pytest.raises(AttestationStatementError):
        _ = _fido2.verify_attestation(attestation_object, PACKED_BASIC.client_data_hash)


def test_a_statement_that_is_not_empty_for_none_is_refused() -> None:
    attestation_object = encode(
        {"fmt": "none", "attStmt": {"x": 1}, "authData": NONE.authenticator_data}
    )

    with pytest.raises(AttestationStatementError):
        _ = _fido2.verify_attestation(attestation_object, NONE.client_data_hash)


def test_a_trust_path_holding_something_other_than_a_certificate_is_refused() -> None:
    certificates = cast("list[object]", PACKED_BASIC.statement["x5c"])
    statement = dict(PACKED_BASIC.statement, x5c=[*certificates, 5])
    attestation_object = encode(
        {"fmt": "packed", "attStmt": statement, "authData": PACKED_BASIC.authenticator_data}
    )

    with pytest.raises(AttestationStatementError, match="x5c"):
        _ = _fido2.verify_attestation(attestation_object, PACKED_BASIC.client_data_hash)


def test_a_fido_u2f_statement_carrying_more_than_its_one_certificate_is_refused() -> None:
    certificates = cast("list[object]", FIDO_U2F.statement["x5c"])
    statement = dict(FIDO_U2F.statement, x5c=[*certificates, *certificates])
    attestation_object = encode(
        {"fmt": "fido-u2f", "attStmt": statement, "authData": FIDO_U2F.authenticator_data}
    )

    with pytest.raises(AttestationStatementError, match="x5c"):
        _ = _fido2.verify_attestation(attestation_object, FIDO_U2F.client_data_hash)


def test_a_scheme_fido2_does_not_implement_is_refused_as_unsupported() -> None:
    statement = dict(PACKED_BASIC.statement, ecdaaKeyId=b"\x01")
    attestation_object = encode(
        {"fmt": "packed", "attStmt": statement, "authData": PACKED_BASIC.authenticator_data}
    )

    with pytest.raises(UnsupportedFeatureError):
        _ = _fido2.verify_attestation(attestation_object, PACKED_BASIC.client_data_hash)


def test_every_attestation_type_fido2_names_is_mapped_one_to_one() -> None:
    mapped = _fido2._ATTESTATION_TYPES
    fido2_types = type(next(iter(mapped)))

    assert len(mapped) == len(fido2_types)
    assert set(mapped.values()) == set(AttestationType)


def test_a_type_with_no_mapping_refuses_the_registration(monkeypatch: pytest.MonkeyPatch) -> None:
    unmapped = {
        fido2_type: ours
        for fido2_type, ours in _fido2._ATTESTATION_TYPES.items()
        if ours is not AttestationType.NONE
    }
    monkeypatch.setattr(_fido2, "_ATTESTATION_TYPES", unmapped)

    with pytest.raises(UnsupportedFeatureError):
        _ = _fido2.verify_attestation(NONE.attestation_object(), NONE.client_data_hash)


def test_signatures_of_every_configured_algorithm_verify() -> None:
    message = b"signed data"
    p256 = ec.generate_private_key(ec.SECP256R1())
    edwards = ed25519.Ed25519PrivateKey.generate()
    rsa_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    assert _fido2.verify_signature(
        cose_key(p256.public_key()), message, p256.sign(message, ec.ECDSA(hashes.SHA256()))
    )
    assert _fido2.verify_signature(cose_key(edwards.public_key()), message, edwards.sign(message))
    assert _fido2.verify_signature(
        cose_key(rsa_key.public_key()),
        message,
        rsa_key.sign(message, padding.PKCS1v15(), hashes.SHA256()),
    )


def test_a_signature_over_other_data_does_not_verify() -> None:
    key = ec.generate_private_key(ec.SECP256R1())
    signature = key.sign(b"other data", ec.ECDSA(hashes.SHA256()))

    assert not _fido2.verify_signature(cose_key(key.public_key()), b"signed data", signature)


@pytest.mark.parametrize(
    "signature",
    [b"", secrets.token_bytes(64), bytes.fromhex("3045022100"), b"\x30\x02\x02\x00"],
    ids=["empty", "random", "truncated-der", "short-der"],
)
def test_garbage_signature_bytes_do_not_verify_and_raise_nothing(signature: bytes) -> None:
    key = ec.generate_private_key(ec.SECP256R1())

    assert not _fido2.verify_signature(cose_key(key.public_key()), b"signed data", signature)


def test_an_ed25519_signature_of_the_wrong_length_does_not_verify() -> None:
    key = ed25519.Ed25519PrivateKey.generate()

    assert not _fido2.verify_signature(cose_key(key.public_key()), b"data", key.sign(b"data")[:63])


@pytest.mark.parametrize(
    "public_key",
    [
        b"\x00",
        b"\xff",
        encode({1: 2, 3: -999, -1: 1}),
        encode({1: 2, 3: -7, -1: 1}),
        encode({1: 2}),
        encode({1: 1, 3: -8, -1: 6, -2: bytes(32)}) + b"\x00",
    ],
    ids=[
        "not-a-map",
        "not-cbor",
        "unsupported-algorithm",
        "missing-coordinates",
        "no-algorithm",
        "trailing-bytes",
    ],
)
def test_a_key_that_cannot_check_a_signature_is_the_generic_refusal(public_key: bytes) -> None:
    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = _fido2.verify_signature(public_key, b"signed data", b"0")


def test_the_algorithm_of_a_cose_key_is_read() -> None:
    key = ed25519.Ed25519PrivateKey.generate()

    assert _fido2.public_key_algorithm(cose_key(key.public_key())) == -8


@pytest.mark.parametrize("public_key", [b"\x00", encode({1: 2, 3: "ES256"})])
def test_a_key_without_an_integer_algorithm_is_refused(public_key: bytes) -> None:
    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = _fido2.public_key_algorithm(public_key)


def test_an_es256_key_is_written_as_the_cose_key_an_authenticator_stores() -> None:
    key = ec.generate_private_key(ec.SECP256R1())

    encoded = _fido2.cose_es256_key(key.public_key())

    assert encoded == cose_key(key.public_key())
    assert _fido2.verify_signature(
        encoded, b"signed data", key.sign(b"signed data", ec.ECDSA(hashes.SHA256()))
    )


@pytest.mark.parametrize(
    ("rp_id", "origin", "covered"),
    [
        ("example.com", "https://example.com", True),
        ("example.com", "https://login.example.com", True),
        ("example.com", "https://example.com:8443", True),
        ("example.com", "https://evil.com", False),
        ("example.com", "https://example.com.evil.com", False),
        ("example.com", "http://example.com", False),
        ("localhost", "http://localhost:8000", True),
        ("com", "https://example.com", False),
    ],
)
def test_an_rp_id_covers_its_own_origins_alone(rp_id: str, origin: str, covered: bool) -> None:
    assert _fido2.rp_id_covers(rp_id, origin) is covered
