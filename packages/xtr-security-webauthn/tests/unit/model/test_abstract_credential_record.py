"""The stored credential record every class of one starts from."""

from __future__ import annotations

import datetime
from uuid import UUID

from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport
from xtr_security_webauthn.model.abstract_credential_record import AbstractCredentialRecord
from xtr_security_webauthn.public_key_credential_descriptor import PublicKeyCredentialDescriptor

_CREATED_AT = datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC)


def test_a_new_record_starts_unused_with_the_defaults_of_an_unattested_key() -> None:
    record = AbstractCredentialRecord(b"\x01" * 16, b"\x02" * 32, b"\xa0", created_at=_CREATED_AT)

    assert record.get_credential_id() == b"\x01" * 16
    assert record.get_user_handle() == b"\x02" * 32
    assert record.get_public_key() == b"\xa0"
    assert record.get_sign_count() == 0
    assert record.get_transports() == ()
    assert record.get_aaguid() == UUID(int=0)
    assert record.get_attestation_format() == "none"
    assert record.get_attestation_type() is AttestationType.NONE
    assert not record.is_attestation_trusted()
    assert record.get_trust_path() == ()
    assert not record.is_backup_eligible()
    assert not record.is_backed_up()
    assert not record.is_uv_initialized()
    assert record.is_discoverable() is None
    assert record.get_rp_id() is None
    assert record.get_label() == ""
    assert record.get_created_at() == _CREATED_AT
    assert record.get_last_used_at() is None
    assert record.get_usage_count() == 0
    assert record.get_last_challenge_digest() is None


def test_every_value_it_is_given_is_kept() -> None:
    used_at = datetime.datetime(2026, 2, 1, tzinfo=datetime.UTC)
    record = AbstractCredentialRecord(
        b"\x01" * 16,
        b"\x02" * 32,
        b"\xa0",
        created_at=_CREATED_AT,
        sign_count=7,
        transports=(AuthenticatorTransport.USB,),
        aaguid=UUID(int=5),
        attestation_format="packed",
        attestation_type=AttestationType.BASIC,
        attestation_trusted=True,
        trust_path=(b"\x30",),
        backup_eligible=True,
        backup_state=True,
        uv_initialized=True,
        discoverable=False,
        rp_id="example.com",
        label="Phone",
        last_used_at=used_at,
        usage_count=3,
        last_challenge_digest="abc",
    )

    assert record.get_sign_count() == 7
    assert record.get_transports() == (AuthenticatorTransport.USB,)
    assert record.get_aaguid() == UUID(int=5)
    assert record.get_attestation_format() == "packed"
    assert record.get_attestation_type() is AttestationType.BASIC
    assert record.is_attestation_trusted()
    assert record.get_trust_path() == (b"\x30",)
    assert record.is_backup_eligible()
    assert record.is_backed_up()
    assert record.is_uv_initialized()
    assert record.is_discoverable() is False
    assert record.get_rp_id() == "example.com"
    assert record.get_label() == "Phone"
    assert record.get_last_used_at() == used_at
    assert record.get_usage_count() == 3
    assert record.get_last_challenge_digest() == "abc"


def test_it_names_itself_to_the_browser_by_its_id_and_transports() -> None:
    record = AbstractCredentialRecord(
        b"\x01" * 16,
        b"\x02" * 32,
        b"\xa0",
        created_at=_CREATED_AT,
        transports=(AuthenticatorTransport.INTERNAL,),
    )

    assert record.to_public_key_credential_descriptor() == PublicKeyCredentialDescriptor(
        id=b"\x01" * 16, transports=(AuthenticatorTransport.INTERNAL,)
    )


def test_its_text_form_shows_no_key_and_the_id_masked() -> None:
    record = AbstractCredentialRecord(
        bytes(range(16)), b"\x02" * 32, b"secret-key", created_at=_CREATED_AT
    )

    shown = repr(record)

    assert "AAECAw...(16 bytes)" in shown
    assert "secret-key" not in shown
    assert "AAECAwQFBgcICQoLDA0ODw" not in shown
