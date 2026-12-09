"""The user a passkey is registered for, as the browser is told of them."""

from __future__ import annotations

import pytest

from xtr_security_webauthn._placeholders import PLACEHOLDER_USER_HANDLE
from xtr_security_webauthn.exception import InvalidDataError
from xtr_security_webauthn.public_key_credential_user_entity import PublicKeyCredentialUserEntity


def test_it_is_written_as_webauthn_json() -> None:
    entity = PublicKeyCredentialUserEntity(id=b"\x01\x02", name="alice", display_name="Alice")

    assert entity.to_json() == {"id": "AQI", "name": "alice", "displayName": "Alice"}


def test_what_it_writes_reads_back() -> None:
    entity = PublicKeyCredentialUserEntity(id=bytes(32), name="alice", display_name="")

    assert PublicKeyCredentialUserEntity.from_json(entity.to_json()) == entity


@pytest.mark.parametrize("handle", [b"", bytes(65)])
def test_a_handle_of_no_bytes_or_over_sixty_four_is_refused(handle: bytes) -> None:
    with pytest.raises(InvalidDataError):
        _ = PublicKeyCredentialUserEntity(id=handle, name="alice", display_name="Alice")


def test_the_longest_handle_is_kept() -> None:
    handle = b"\x01" * 64

    assert PublicKeyCredentialUserEntity(id=handle, name="a", display_name="A").id == handle


def test_it_refuses_the_placeholder_handle_as_its_id() -> None:
    with pytest.raises(InvalidDataError, match="placeholder"):
        _ = PublicKeyCredentialUserEntity(
            id=PLACEHOLDER_USER_HANDLE,
            name="alice",
            display_name="Alice",
        )


def test_a_document_carrying_the_placeholder_handle_is_refused() -> None:
    document = {"id": "A" * 86, "name": "alice", "displayName": "Alice"}

    with pytest.raises(InvalidDataError, match="placeholder"):
        _ = PublicKeyCredentialUserEntity.from_json(document)


def test_a_document_missing_its_display_name_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = PublicKeyCredentialUserEntity.from_json({"id": "AQI", "name": "alice"})
