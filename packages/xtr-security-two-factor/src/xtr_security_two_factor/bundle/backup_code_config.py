"""Which class a deployment's backup codes are."""

from __future__ import annotations

# The kernel reads a bundle configuration's annotations at runtime, so the
# model's base cannot hide under TYPE_CHECKING.
from dataclasses import dataclass, field

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_two_factor.model.abstract_backup_code import AbstractBackupCode
from xtr_security_two_factor.model.backup_code import BackupCode

__all__ = ["BackupCodeConfig"]


@dataclass(frozen=True, slots=True)
class BackupCodeConfig:
    """The class this deployment keeps its backup codes as.

    The shipped :class:`~xtr_security_two_factor.model.BackupCode` is enough
    for a deployment that needs nothing of its own. One that needs columns
    beside the code names its own class here, and every backup code the
    second step stores is one of it. Kept in a database, the class is the
    application's to map, with
    :class:`~xtr_security_two_factor.persistence.mapping.BackupCodeMappingMixin`
    for the code's columns; the stored repository reads and writes it, and
    the shipped table is left out.

    Attributes:
        classname: The class backup codes are, which must carry
            :class:`~xtr_security_two_factor.model.AbstractBackupCode`'s
            behaviour.

    Raises:
        InvalidConfigurationError: When ``classname`` does not derive from
            ``AbstractBackupCode``.
    """

    classname: type[AbstractBackupCode] = field(default=BackupCode)

    def __post_init__(self) -> None:
        """Refuse a class that is not a backup code."""
        _refuse_unless_a_backup_code(self.classname)


def _refuse_unless_a_backup_code(configured: object) -> None:
    """Refuse ``configured`` unless it is a class carrying a backup code's behaviour.

    Takes a plain object on purpose: the field's annotation says what a backup
    code class is, but a configuration is written in an application that may
    never be type-checked, so the guard has to be a real one.

    Raises:
        InvalidConfigurationError: When ``configured`` is not a subclass of
            ``AbstractBackupCode``.
    """
    if not isinstance(configured, type) or not issubclass(configured, AbstractBackupCode):
        raise InvalidConfigurationError(
            f'The setting "backup_code.classname" is {configured!r}, which is not a subclass of '
            f"{AbstractBackupCode.__module__}.{AbstractBackupCode.__qualname__}; a backup code "
            "class carries that base's behaviour.",
        )
