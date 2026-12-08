"""The columns an application's own enrolment class inherits."""

from __future__ import annotations

import pytest
from sqlalchemy.orm.exc import UnmappedClassError

from tests.support.app_models import AppTotpCredential
from xtr_security_two_factor.persistence.mapping._fields import TOTP_CREDENTIAL
from xtr_security_two_factor.persistence.mapping.mapped_table import mapped_table
from xtr_security_two_factor.persistence.mapping.totp_credential_mapping_mixin import (
    TotpCredentialMappingMixin,
)
from xtr_security_two_factor.persistence.type.utc_datetime import UtcDateTime


def test_the_mixin_has_no_table_of_its_own() -> None:
    with pytest.raises(UnmappedClassError):
        _ = mapped_table(TotpCredentialMappingMixin)


def test_it_declares_no_identifier_of_its_own() -> None:
    assert not hasattr(TotpCredentialMappingMixin, "_identifier")


def test_every_column_of_an_enrolment_lands_on_the_class_it_is_mixed_into() -> None:
    table = mapped_table(AppTotpCredential)

    assert set(TOTP_CREDENTIAL.values()) <= set(table.c.keys())


def test_every_column_has_the_shape_the_shipped_table_gives_it() -> None:
    table = mapped_table(AppTotpCredential)

    assert isinstance(table.c["confirmed_at"].type, UtcDateTime)
    assert table.c["confirmed_at"].nullable is True
    assert table.c["secret"].nullable is False


def test_the_applications_own_column_is_left_beside_them() -> None:
    assert "device_name" in mapped_table(AppTotpCredential).c
