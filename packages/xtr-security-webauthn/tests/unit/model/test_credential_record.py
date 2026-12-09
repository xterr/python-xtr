"""The stored credential record a deployment gets when it asks for nothing more."""

from __future__ import annotations

import datetime

from xtr_security_webauthn.model.abstract_credential_record import AbstractCredentialRecord
from xtr_security_webauthn.model.credential_record import CredentialRecord


def test_it_is_the_abstract_record_a_deployment_extends() -> None:
    assert issubclass(CredentialRecord, AbstractCredentialRecord)


def test_it_is_built_as_the_abstract_record_is() -> None:
    created_at = datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC)

    record = CredentialRecord(b"\x01" * 16, b"\x02" * 32, b"\xa0", created_at=created_at)

    assert record.get_created_at() == created_at
