"""Backup codes: single-use codes a user keeps for when the authenticator app is out of reach.

:class:`BackupCodeManager` (a :class:`BackupCodeManagerInterface`) issues a set,
shown once and kept only as hashes, and spends a code at most once; the
:class:`~xtr_security_two_factor.event_listener.CheckBackupCodeListener` accepts
one wherever a provider's code is asked for.
"""

from __future__ import annotations

from .backup_code_manager import BackupCodeManager
from .backup_code_manager_interface import BackupCodeManagerInterface

__all__ = ["BackupCodeManager", "BackupCodeManagerInterface"]
