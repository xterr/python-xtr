"""The columns an application's own backup code class inherits."""

from __future__ import annotations

import pytest
from sqlalchemy.orm.exc import UnmappedClassError

from tests.support.app_models import AppBackupCode
from xtr_security_two_factor.persistence.mapping._fields import BACKUP_CODE
from xtr_security_two_factor.persistence.mapping.backup_code_mapping_mixin import (
    BackupCodeMappingMixin,
)
from xtr_security_two_factor.persistence.mapping.mapped_table import mapped_table


def test_the_mixin_has_no_table_of_its_own() -> None:
    with pytest.raises(UnmappedClassError):
        _ = mapped_table(BackupCodeMappingMixin)


def test_it_declares_no_identifier_of_its_own() -> None:
    assert not hasattr(BackupCodeMappingMixin, "_identifier")


def test_every_column_of_a_code_lands_on_the_class_it_is_mixed_into() -> None:
    table = mapped_table(AppBackupCode)

    assert set(BACKUP_CODE.values()) <= set(table.c.keys())
    assert "batch" in table.c
