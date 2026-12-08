"""What a stored backup code answers to."""

from __future__ import annotations

from tests.support.models import a_backup_code
from xtr_security_two_factor.model.backup_code_interface import BackupCodeInterface


def test_the_shipped_backup_code_answers_to_it() -> None:
    assert isinstance(a_backup_code(), BackupCodeInterface)


def test_an_object_holding_nothing_does_not() -> None:
    assert not isinstance(object(), BackupCodeInterface)
