"""The stored backup code a deployment gets when it asks for no columns of its own."""

from __future__ import annotations

from .abstract_backup_code import AbstractBackupCode

__all__ = ["BackupCode"]


class BackupCode(AbstractBackupCode):
    """A backup code, with exactly what the second step needs.

    The default behind the ``backup_code.classname`` setting, and the class
    the shipped table is mapped to. It adds nothing: a deployment that needs
    more extends
    :class:`~xtr_security_two_factor.model.abstract_backup_code.AbstractBackupCode`
    or this class and names the result in that setting.
    """
