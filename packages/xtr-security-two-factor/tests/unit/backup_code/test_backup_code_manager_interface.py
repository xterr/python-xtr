"""What issues a user's backup codes, and checks and spends one."""

from __future__ import annotations

from xtr_event_dispatcher import EventDispatcher
from xtr_password_hasher import PlaintextPasswordHasher

from xtr_security_two_factor.backup_code.backup_code_manager import BackupCodeManager
from xtr_security_two_factor.backup_code.backup_code_manager_interface import (
    BackupCodeManagerInterface,
)
from xtr_security_two_factor.repository.in_memory.backup_code_repository import (
    BackupCodeRepository,
)


def test_the_shipped_manager_answers_to_it() -> None:
    manager = BackupCodeManager(
        BackupCodeRepository(), PlaintextPasswordHasher(), EventDispatcher()
    )

    assert isinstance(manager, BackupCodeManagerInterface)


def test_an_object_issuing_no_code_does_not() -> None:
    assert not isinstance(object(), BackupCodeManagerInterface)
