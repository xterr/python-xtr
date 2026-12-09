"""A credential named to the browser, to use or to leave out."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport
from xtr_security_webauthn.exception import InvalidDataError
from xtr_security_webauthn.public_key_credential_descriptor import PublicKeyCredentialDescriptor


def test_it_is_written_with_its_transports() -> None:
    descriptor = PublicKeyCredentialDescriptor(
        id=b"\x01\x02",
        transports=(AuthenticatorTransport.INTERNAL, AuthenticatorTransport.HYBRID),
    )

    assert descriptor.to_json() == {
        "type": "public-key",
        "id": "AQI",
        "transports": ["internal", "hybrid"],
    }


def test_it_is_written_without_transports_when_it_has_none() -> None:
    assert PublicKeyCredentialDescriptor(id=b"\x01").to_json() == {"type": "public-key", "id": "AQ"}


def test_what_it_writes_reads_back() -> None:
    transports = (AuthenticatorTransport.USB,)
    descriptor = PublicKeyCredentialDescriptor(id=bytes(16), transports=transports)

    assert PublicKeyCredentialDescriptor.from_json(descriptor.to_json()) == descriptor


def test_an_empty_id_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = PublicKeyCredentialDescriptor(id=b"")


def test_a_document_of_another_type_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = PublicKeyCredentialDescriptor.from_json({"type": "password", "id": "AQ"})


def test_a_document_naming_an_unknown_transport_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = PublicKeyCredentialDescriptor.from_json(
            {"type": "public-key", "id": "AQ", "transports": ["teleport"]}
        )
