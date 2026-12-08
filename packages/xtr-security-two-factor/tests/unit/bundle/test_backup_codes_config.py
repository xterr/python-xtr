"""Backup codes as a second factor, described as inert data."""

from __future__ import annotations

import re

import pytest

from xtr_security_two_factor.bundle.backup_codes_config import BackupCodesConfig
from xtr_security_two_factor.exception import InvalidConfigurationError


def test_they_are_off_unless_switched_on() -> None:
    assert not BackupCodesConfig().enabled


def test_a_set_has_ten_codes_by_default() -> None:
    assert BackupCodesConfig().count == 10


def test_a_set_of_no_code_is_refused_naming_the_setting() -> None:
    with pytest.raises(InvalidConfigurationError, match=re.escape('"backup_codes.count"')):
        _ = BackupCodesConfig(count=0)
