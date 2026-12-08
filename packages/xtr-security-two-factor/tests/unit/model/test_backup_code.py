"""The stored backup code a deployment gets when it asks for no columns of its own."""

from __future__ import annotations

from xtr_security_two_factor.model.abstract_backup_code import AbstractBackupCode
from xtr_security_two_factor.model.backup_code import BackupCode


def test_it_is_the_abstract_backup_code() -> None:
    assert issubclass(BackupCode, AbstractBackupCode)


def test_it_adds_nothing_to_it() -> None:
    added = {name for name in vars(BackupCode) if not name.startswith("_")}

    assert added == set()
