"""The virtual authenticator answers both ceremonies as a real one would, every switch honoured."""

from __future__ import annotations

import base64
import hashlib
import json
from typing import Literal, cast

import pytest
from cryptography import x509

from tests.support.certificates import CertificateAuthority
from tests.support.virtual_authenticator import EDDSA, ES256, Flags, VirtualAuthenticator
from xtr_security_webauthn import _fido2
from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.authenticator_assertion_response import AuthenticatorAssertionResponse
from xtr_security_webauthn.authenticator_attestation_response import (
    AuthenticatorAttestationResponse,
)
from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport
from xtr_security_webauthn.public_key_credential import PublicKeyCredential
from xtr_security_webauthn.public_key_credential_loader import PublicKeyCredentialLoader

_CHALLENGE = bytes(range(32))
_USER_HANDLE = b"\x07" * 32


def _attestation(document: dict[str, object]) -> AuthenticatorAttestationResponse:
    credential = PublicKeyCredentialLoader().load(json.dumps(document).encode())
    assert isinstance(credential.response, AuthenticatorAttestationResponse)
    return credential.response


def _assertion(document: dict[str, object]) -> AuthenticatorAssertionResponse:
    credential = PublicKeyCredential.from_json(document)
    assert isinstance(credential.response, AuthenticatorAssertionResponse)
    return credential.response


def _client_data(client_data_json: bytes) -> dict[str, object]:
    return cast("dict[str, object]", json.loads(client_data_json))


def test_a_registration_without_attestation_is_what_a_browser_posts() -> None:
    document, credential = VirtualAuthenticator().create(_CHALLENGE, _USER_HANDLE)

    response = _attestation(document)
    attestation = _fido2.read_attestation_object(response.attestation_object)
    attested = attestation.authenticator_data.attested_credential_data
    assert attestation.fmt == "none"
    assert attested is not None
    assert attested.credential_id == credential.credential_id
    assert attested.public_key == credential.public_key
    assert response.transports == (AuthenticatorTransport.INTERNAL, AuthenticatorTransport.HYBRID)
    assert response.public_key_algorithm == ES256
    assert document["clientExtensionResults"] == {"credProps": {"rk": True}}
    assert credential.user_handle == _USER_HANDLE


def test_its_client_data_names_the_ceremony_the_challenge_and_the_origin() -> None:
    document, _ = VirtualAuthenticator(rp_id="example.com").create(_CHALLENGE, _USER_HANDLE)

    client_data = _client_data(_attestation(document).client_data_json)

    assert client_data == {
        "type": "webauthn.create",
        "challenge": base64.urlsafe_b64encode(_CHALLENGE).rstrip(b"=").decode(),
        "origin": "https://example.com",
    }


@pytest.mark.parametrize(
    ("attestation", "expected"),
    [
        ("none", AttestationType.NONE),
        ("self", AttestationType.SELF),
        ("basic", AttestationType.BASIC),
    ],
)
def test_each_attestation_maps_to_its_type(
    attestation: Literal["none", "self", "basic"], expected: AttestationType
) -> None:
    authority = CertificateAuthority.mint()
    authenticator = VirtualAuthenticator(certificate_authority=authority)
    document, _ = authenticator.create(_CHALLENGE, _USER_HANDLE, attestation=attestation)
    response = _attestation(document)
    client_data_hash = hashlib.sha256(response.client_data_json).digest()

    verified, _, _ = _fido2.verify_attestation(response.attestation_object, client_data_hash)

    assert verified is expected


def test_a_basic_attestation_is_certified_under_the_authority_it_was_given() -> None:
    authority = CertificateAuthority.mint()
    document, _ = VirtualAuthenticator(certificate_authority=authority).create(
        _CHALLENGE, _USER_HANDLE, attestation="basic"
    )
    response = _attestation(document)

    _, trust_path, _ = _fido2.verify_attestation(
        response.attestation_object, hashlib.sha256(response.client_data_json).digest()
    )

    leaf = x509.load_der_x509_certificate(trust_path[0])
    leaf.verify_directly_issued_by(x509.load_der_x509_certificate(authority.root))


def test_an_eddsa_credential_signs_with_ed25519() -> None:
    authenticator = VirtualAuthenticator(algorithm=EDDSA)
    document, credential = authenticator.create(_CHALLENGE, _USER_HANDLE, attestation="self")
    response = _attestation(document)

    verified, _, _ = _fido2.verify_attestation(
        response.attestation_object, hashlib.sha256(response.client_data_json).digest()
    )

    assert verified is AttestationType.SELF
    assert _fido2.public_key_algorithm(credential.public_key) == EDDSA


def test_the_flags_and_the_counter_are_written_as_switched() -> None:
    flags = Flags(user_present=False, user_verified=False, backup_eligible=True, backup_state=True)
    document, _ = VirtualAuthenticator().create(_CHALLENGE, _USER_HANDLE, flags=flags, sign_count=9)

    data = _fido2.read_attestation_object(_attestation(document).attestation_object)

    authenticator_data = data.authenticator_data
    assert not authenticator_data.user_present
    assert not authenticator_data.user_verified
    assert authenticator_data.backup_eligible
    assert authenticator_data.backup_state
    assert authenticator_data.sign_count == 9


def test_the_client_data_switches_are_written() -> None:
    document, _ = VirtualAuthenticator().create(
        _CHALLENGE,
        _USER_HANDLE,
        origin="https://evil.test",
        top_origin="https://top.test",
        client_data_type="webauthn.get",
    )

    client_data = _client_data(_attestation(document).client_data_json)

    assert client_data["origin"] == "https://evil.test"
    assert client_data["topOrigin"] == "https://top.test"
    assert client_data["crossOrigin"] is True
    assert client_data["type"] == "webauthn.get"


def test_the_rp_id_switch_changes_the_hash_alone() -> None:
    document, _ = VirtualAuthenticator(rp_id="example.com").create(
        _CHALLENGE, _USER_HANDLE, rp_id="other.test"
    )

    response = _attestation(document)
    data = _fido2.read_attestation_object(response.attestation_object)

    assert data.authenticator_data.rp_id_hash == hashlib.sha256(b"other.test").digest()
    assert _client_data(response.client_data_json)["origin"] == "https://example.com"


def test_a_raw_id_can_differ_from_the_attested_id() -> None:
    document, credential = VirtualAuthenticator().create(
        _CHALLENGE, _USER_HANDLE, raw_id=b"\x01" * 16
    )

    loaded = PublicKeyCredentialLoader().load(json.dumps(document).encode())

    assert loaded.raw_id == b"\x01" * 16
    assert credential.credential_id != loaded.raw_id


def test_extensions_and_credential_properties_are_written_as_switched() -> None:
    document, _ = VirtualAuthenticator().create(
        _CHALLENGE,
        _USER_HANDLE,
        resident_key=None,
        client_extension_results={"appidExclude": False},
        authenticator_extensions={"credProtect": 2},
    )

    data = _fido2.read_attestation_object(_attestation(document).attestation_object)

    assert document["clientExtensionResults"] == {"appidExclude": False}
    assert data.authenticator_data.extensions == {"credProtect": 2}


def test_an_assertion_is_signed_over_the_raw_bytes_it_sends() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(_CHALLENGE, _USER_HANDLE)

    response = _assertion(authenticator.get(credential, _CHALLENGE))

    signed = response.authenticator_data + hashlib.sha256(response.client_data_json).digest()
    assert _fido2.verify_signature(credential.public_key, signed, response.signature)
    assert response.user_handle == _USER_HANDLE
    assert _client_data(response.client_data_json)["type"] == "webauthn.get"


def test_each_assertion_counts_one_more_signature() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(_CHALLENGE, _USER_HANDLE)

    first = _assertion(authenticator.get(credential, _CHALLENGE))
    second = _assertion(authenticator.get(credential, _CHALLENGE))

    assert _fido2.read_authenticator_data(first.authenticator_data).sign_count == 1
    assert _fido2.read_authenticator_data(second.authenticator_data).sign_count == 2


def test_an_authenticator_that_does_not_count_answers_zero() -> None:
    authenticator = VirtualAuthenticator(counting=False)
    _, credential = authenticator.create(_CHALLENGE, _USER_HANDLE)

    response = _assertion(authenticator.get(credential, _CHALLENGE))

    assert _fido2.read_authenticator_data(response.authenticator_data).sign_count == 0


def test_an_assertion_honours_every_switch() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(_CHALLENGE, _USER_HANDLE)

    document = authenticator.get(
        credential,
        _CHALLENGE,
        flags=Flags(user_verified=False, backup_eligible=True),
        sign_count=5,
        user_handle=b"\x09" * 32,
        raw_id=b"\x02" * 16,
        origin="https://evil.test",
        rp_id="other.test",
        authenticator_extensions={"credProtect": 1},
    )

    response = _assertion(document)
    data = _fido2.read_authenticator_data(response.authenticator_data)
    assert not data.user_verified
    assert data.backup_eligible
    assert data.sign_count == 5
    assert data.rp_id_hash == hashlib.sha256(b"other.test").digest()
    assert data.extensions == {"credProtect": 1}
    assert response.user_handle == b"\x09" * 32
    assert document["rawId"] == "AgICAgICAgICAgICAgICAg"
    assert _client_data(response.client_data_json)["origin"] == "https://evil.test"


def test_an_assertion_can_carry_no_user_handle() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(_CHALLENGE, _USER_HANDLE)

    response = _assertion(authenticator.get(credential, _CHALLENGE, omit_user_handle=True))

    assert response.user_handle is None


def test_an_assertion_can_carry_a_signature_of_its_own() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(_CHALLENGE, _USER_HANDLE)

    response = _assertion(authenticator.get(credential, _CHALLENGE, signature=b"\x30\x00"))

    assert response.signature == b"\x30\x00"


def test_an_assertion_signs_client_data_given_as_is() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(_CHALLENGE, _USER_HANDLE)
    client_data_json = b'{ "origin": "https://testserver", "type": "webauthn.get" }'

    document = authenticator.get(credential, _CHALLENGE, client_data_json=client_data_json)

    response = _assertion(document)

    signed = response.authenticator_data + hashlib.sha256(client_data_json).digest()
    assert response.client_data_json == client_data_json
    assert _fido2.verify_signature(credential.public_key, signed, response.signature)
