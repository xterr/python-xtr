"""Where credential records are kept, each written by one conditional statement."""

from __future__ import annotations

from xtr_security_webauthn.repository import in_memory
from xtr_security_webauthn.repository.credential_record_repository_interface import (
    CredentialRecordRepositoryInterface,
)


def test_the_store_kept_in_this_process_satisfies_it() -> None:
    assert isinstance(in_memory.CredentialRecordRepository(), CredentialRecordRepositoryInterface)


def test_something_else_does_not() -> None:
    assert not isinstance(object(), CredentialRecordRepositoryInterface)
