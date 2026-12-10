"""The site a passkey is made for, as the browser is told of it."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.exception import InvalidDataError
from xtr_security_webauthn.public_key_credential_rp_entity import PublicKeyCredentialRpEntity


def test_it_is_written_as_webauthn_json() -> None:
    entity = PublicKeyCredentialRpEntity(id="example.com", name="Example")

    assert entity.to_json() == {"id": "example.com", "name": "Example"}


def test_what_it_writes_reads_back() -> None:
    entity = PublicKeyCredentialRpEntity(id="example.com", name="Example")

    assert PublicKeyCredentialRpEntity.from_json(entity.to_json()) == entity


@pytest.mark.parametrize(("rp_id", "name"), [("", "Example"), ("example.com", "")])
def test_an_empty_id_or_name_is_refused(rp_id: str, name: str) -> None:
    with pytest.raises(InvalidDataError):
        _ = PublicKeyCredentialRpEntity(id=rp_id, name=name)


def test_a_document_missing_its_name_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = PublicKeyCredentialRpEntity.from_json({"id": "example.com"})
