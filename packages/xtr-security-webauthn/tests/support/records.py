"""Credential records and user entities for the storage tests, as a registration makes them."""

from __future__ import annotations

import datetime
from typing import Final, final
from uuid import UUID

from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport
from xtr_security_webauthn.model.credential_record import CredentialRecord
from xtr_security_webauthn.model.user_entity import UserEntity
from xtr_security_webauthn.public_key_credential_user_entity import PublicKeyCredentialUserEntity

__all__ = [
    "AAGUID",
    "CREDENTIAL_ID",
    "EARLIER",
    "HANDLE",
    "LATER",
    "NOW",
    "OTHER_HANDLE",
    "BareUserEntity",
    "a_credential_record",
    "a_user_entity",
]

NOW: Final = datetime.datetime(2026, 3, 1, 12, tzinfo=datetime.UTC)
EARLIER: Final = NOW - datetime.timedelta(days=1)
LATER: Final = NOW + datetime.timedelta(hours=1)
HANDLE: Final = b"\x01" * 32
OTHER_HANDLE: Final = b"\x02" * 32
CREDENTIAL_ID: Final = b"\xaa" * 16
AAGUID: Final = UUID("01020304-0506-0708-090a-0b0c0d0e0f10")


def a_credential_record(
    credential_id: bytes = CREDENTIAL_ID,
    *,
    user_handle: bytes = HANDLE,
    created_at: datetime.datetime = EARLIER,
    label: str = "",
) -> CredentialRecord:
    """Return a record of a passkey a trusted, synced registration made."""
    return CredentialRecord(
        credential_id,
        user_handle,
        b"cose-key",
        created_at=created_at,
        sign_count=4,
        transports=(AuthenticatorTransport.INTERNAL, AuthenticatorTransport.HYBRID),
        aaguid=AAGUID,
        attestation_format="packed",
        attestation_type=AttestationType.BASIC,
        attestation_trusted=True,
        trust_path=(b"\x30\x01", b"\x30\x02"),
        backup_eligible=True,
        backup_state=False,
        uv_initialized=True,
        discoverable=True,
        rp_id="example.com",
        label=label,
    )


def a_user_entity(
    user_identifier: str = "ada",
    *,
    user_handle: bytes = HANDLE,
    realm: str = "default",
    display_name: str = "Ada",
) -> UserEntity:
    """Return the entity of ``user_identifier`` in ``realm``, made before now."""
    return UserEntity(
        user_handle, realm, user_identifier, display_name=display_name, created_at=EARLIER
    )


@final
class BareUserEntity:
    """A user entity of an application's own that does not derive from the shipped base.

    It refuses nothing, so a store is shown refusing a handle on its own.
    """

    def __init__(self, user_handle: bytes, user_identifier: str = "ada") -> None:
        self._user_handle = user_handle
        self._user_identifier = user_identifier

    def get_user_handle(self) -> bytes:
        return self._user_handle

    def get_realm(self) -> str:
        return "default"

    def get_user_identifier(self) -> str:
        return self._user_identifier

    def get_display_name(self) -> str:
        return self._user_identifier

    def get_created_at(self) -> datetime.datetime:
        return EARLIER

    def to_public_key_credential_user_entity(self) -> PublicKeyCredentialUserEntity:
        return PublicKeyCredentialUserEntity(
            id=self._user_handle, name=self._user_identifier, display_name=self._user_identifier
        )
