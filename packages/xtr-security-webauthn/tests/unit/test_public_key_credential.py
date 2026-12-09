"""A credential the browser answered a ceremony with, as the server reads it."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.authentication_extensions import AuthenticationExtensions
from xtr_security_webauthn.authenticator_assertion_response import AuthenticatorAssertionResponse
from xtr_security_webauthn.authenticator_attachment import AuthenticatorAttachment
from xtr_security_webauthn.authenticator_attestation_response import (
    AuthenticatorAttestationResponse,
)
from xtr_security_webauthn.exception import InvalidDataError
from xtr_security_webauthn.public_key_credential import PublicKeyCredential

_ATTESTATION: dict[str, object] = {"clientDataJSON": "eyJ9", "attestationObject": "oWM"}
_ASSERTION: dict[str, object] = {
    "clientDataJSON": "eyJ9",
    "authenticatorData": "AAEC",
    "signature": "MEU",
}


def _document(**members: object) -> dict[str, object]:
    return {"id": "AQID", "rawId": "AQID", "type": "public-key", "response": _ASSERTION, **members}


def test_its_id_is_the_base64url_of_its_raw_id() -> None:
    credential = PublicKeyCredential.from_json(_document())

    assert credential.raw_id == b"\x01\x02\x03"
    assert credential.id == "AQID"


def test_a_response_carrying_a_signature_is_an_assertion() -> None:
    credential = PublicKeyCredential.from_json(_document())

    assert isinstance(credential.response, AuthenticatorAssertionResponse)


def test_a_response_carrying_an_attestation_object_alone_is_an_attestation() -> None:
    credential = PublicKeyCredential.from_json(_document(response=_ATTESTATION))

    assert isinstance(credential.response, AuthenticatorAttestationResponse)


def test_the_attachment_and_the_extension_results_are_read() -> None:
    credential = PublicKeyCredential.from_json(
        _document(
            authenticatorAttachment="platform",
            clientExtensionResults={"credProps": {"rk": True}},
        )
    )

    assert credential.authenticator_attachment is AuthenticatorAttachment.PLATFORM
    assert credential.client_extension_results == AuthenticationExtensions(
        {"credProps": {"rk": True}}
    )


def test_an_attachment_it_does_not_know_reads_as_none() -> None:
    credential = PublicKeyCredential.from_json(_document(authenticatorAttachment="orbital"))

    assert credential.authenticator_attachment is None


def test_absent_extension_results_read_as_none() -> None:
    assert PublicKeyCredential.from_json(_document()).client_extension_results.to_json() == {}


def test_an_id_that_is_not_its_raw_id_is_refused() -> None:
    with pytest.raises(InvalidDataError, match="rawId"):
        _ = PublicKeyCredential.from_json(_document(id="AQIE"))


def test_a_credential_of_another_type_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = PublicKeyCredential.from_json(_document(type="password"))


def test_a_response_that_is_neither_kind_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = PublicKeyCredential.from_json(_document(response={"clientDataJSON": "eyJ9"}))


def test_an_empty_raw_id_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = PublicKeyCredential(
            raw_id=b"",
            response=AuthenticatorAssertionResponse(
                client_data_json=b"{}",
                authenticator_data=b"\x00",
                signature=b"0",
            ),
        )
