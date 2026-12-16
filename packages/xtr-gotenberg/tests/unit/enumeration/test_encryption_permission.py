from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import EncryptionPermission


@pytest.mark.parametrize("permission", list(EncryptionPermission))
def test_a_permission_is_sent_as_the_key_gotenberg_reads(
    permission: EncryptionPermission,
) -> None:
    assert f"{permission}" == permission.value


def test_a_permission_is_read_back_from_its_key() -> None:
    assert EncryptionPermission("printHighQuality") is EncryptionPermission.PRINT_HIGH_QUALITY
