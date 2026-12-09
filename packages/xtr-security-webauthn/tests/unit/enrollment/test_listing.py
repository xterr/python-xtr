"""A passkey as the passkey list shows it, and the data a page signals the browser."""

from __future__ import annotations

import pytest

from tests.support.records import CREDENTIAL_ID, HANDLE, LATER, a_credential_record
from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn.enrollment._listing import listed_passkey, signal_data
from xtr_security_webauthn.public_key_credential_user_entity import PublicKeyCredentialUserEntity

pytestmark = pytest.mark.anyio


async def test_a_passkey_used_says_when() -> None:
    record = a_credential_record().use(
        challenge_digest="digest",
        sign_count=5,
        backup_state=True,
        uv_initialized=True,
        used_at=LATER,
    )

    listed = await listed_passkey(
        record, current=base64url(CREDENTIAL_ID), aaguid_name_provider=None
    )

    assert listed["last_used_at"] == LATER.isoformat()
    assert listed["synced"] is True
    assert listed["current"] is True
    assert "public_key" not in listed
    assert "sign_count" not in listed


def test_the_signal_data_names_the_user_as_told_and_every_passkey() -> None:
    user = PublicKeyCredentialUserEntity(id=HANDLE, name="ada", display_name="Ada L.")

    data = signal_data("example.com", user, [a_credential_record()])

    assert data == {
        "rp_id": "example.com",
        "user_id": base64url(HANDLE),
        "name": "ada",
        "display_name": "Ada L.",
        "all_accepted_credential_ids": [base64url(CREDENTIAL_ID)],
    }
