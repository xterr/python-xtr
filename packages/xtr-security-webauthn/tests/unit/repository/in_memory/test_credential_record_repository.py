"""Credential records kept in this process.

What every repository does is the contract suite's
(``tests/integration/test_repository_contract.py``); this is what only the
store kept in this process does.
"""

from __future__ import annotations

import pytest

from tests.support.records import a_credential_record
from xtr_security_webauthn.repository.in_memory.credential_record_repository import (
    CredentialRecordRepository,
)


@pytest.mark.anyio
async def test_its_text_form_says_how_many_records_it_holds_never_whose() -> None:
    repository = CredentialRecordRepository()
    await repository.save_credential_record(a_credential_record())

    shown = repr(repository)

    assert shown == "CredentialRecordRepository(held=1)"


@pytest.mark.anyio
async def test_a_record_found_is_the_one_stored() -> None:
    repository = CredentialRecordRepository()
    record = a_credential_record()
    await repository.save_credential_record(record)

    assert await repository.find_one_by_credential_id(record.get_credential_id()) is record
