"""The stores of the factors a deployment keeps, as the status command reads them."""

from __future__ import annotations

from xtr_security_two_factor.command._factor_stores import FactorStores
from xtr_security_two_factor.repository.in_memory.backup_code_repository import (
    BackupCodeRepository,
)


def test_a_factor_not_kept_has_no_store() -> None:
    assert FactorStores() == FactorStores(None, None, None, None, None)


def test_a_factor_kept_has_its_store() -> None:
    codes = BackupCodeRepository()

    assert FactorStores(backup_code_repository=codes).backup_code_repository is codes
