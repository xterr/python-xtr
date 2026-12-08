"""Where backup codes are read, replaced, spent and forgotten."""

from __future__ import annotations

from xtr_security_two_factor.repository.backup_code_repository_interface import (
    BackupCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.in_memory.backup_code_repository import (
    BackupCodeRepository,
)


def test_the_in_process_repository_answers_to_it() -> None:
    assert isinstance(BackupCodeRepository(), BackupCodeRepositoryInterface)


def test_an_object_storing_nothing_does_not() -> None:
    assert not isinstance(object(), BackupCodeRepositoryInterface)
