"""Which class a deployment's backup codes are."""

from __future__ import annotations

import re
from typing import cast, final

import pytest

from xtr_security_two_factor.bundle.backup_code_config import BackupCodeConfig
from xtr_security_two_factor.exception import InvalidConfigurationError
from xtr_security_two_factor.model.abstract_backup_code import AbstractBackupCode
from xtr_security_two_factor.model.backup_code import BackupCode


@final
class _OwnBackupCode(AbstractBackupCode):
    """An application's own backup code class."""


def test_the_shipped_backup_code_is_the_default() -> None:
    assert BackupCodeConfig().classname is BackupCode


def test_a_backup_code_class_of_the_applications_own_is_kept() -> None:
    assert BackupCodeConfig(classname=_OwnBackupCode).classname is _OwnBackupCode


def test_a_class_that_is_no_backup_code_is_refused_naming_the_setting() -> None:
    named = cast("type[AbstractBackupCode]", object)

    with pytest.raises(InvalidConfigurationError, match=re.escape('"backup_code.classname"')):
        _ = BackupCodeConfig(classname=named)


def test_something_that_is_no_class_is_refused() -> None:
    named = cast("type[AbstractBackupCode]", "BackupCode")

    with pytest.raises(InvalidConfigurationError, match="AbstractBackupCode"):
        _ = BackupCodeConfig(classname=named)
