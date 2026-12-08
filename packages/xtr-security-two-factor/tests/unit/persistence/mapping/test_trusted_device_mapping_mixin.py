"""The columns an application's own trusted browser class inherits."""

from __future__ import annotations

import pytest
from sqlalchemy.orm.exc import UnmappedClassError

from tests.support.app_models import AppTrustedDevice
from xtr_security_two_factor.persistence.mapping._fields import TRUSTED_DEVICE
from xtr_security_two_factor.persistence.mapping.mapped_table import mapped_table
from xtr_security_two_factor.persistence.mapping.trusted_device_mapping_mixin import (
    TrustedDeviceMappingMixin,
)


def test_the_mixin_has_no_table_of_its_own() -> None:
    with pytest.raises(UnmappedClassError):
        _ = mapped_table(TrustedDeviceMappingMixin)


def test_it_declares_no_identifier_of_its_own() -> None:
    assert not hasattr(TrustedDeviceMappingMixin, "_identifier")


def test_every_column_of_a_browser_lands_on_the_class_it_is_mixed_into() -> None:
    table = mapped_table(AppTrustedDevice)

    assert set(TRUSTED_DEVICE.values()) <= set(table.c.keys())
    assert "country" in table.c
