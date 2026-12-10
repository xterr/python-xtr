"""What a stored credential record answers to."""

from __future__ import annotations

import datetime

from xtr_security_webauthn.model.credential_record import CredentialRecord
from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface


def test_the_shipped_record_satisfies_it() -> None:
    record = CredentialRecord(
        b"\x01" * 16,
        b"\x02" * 32,
        b"\xa0",
        created_at=datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC),
    )

    assert isinstance(record, CredentialRecordInterface)


def test_something_else_does_not() -> None:
    assert not isinstance(object(), CredentialRecordInterface)
