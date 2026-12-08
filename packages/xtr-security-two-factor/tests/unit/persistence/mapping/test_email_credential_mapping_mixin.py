"""The columns an application's own email address class inherits."""

from __future__ import annotations

import pytest
from sqlalchemy.orm.exc import UnmappedClassError

from tests.support.app_models import AppEmailCredential
from xtr_security_two_factor.persistence.mapping._fields import EMAIL_CREDENTIAL
from xtr_security_two_factor.persistence.mapping.email_credential_mapping_mixin import (
    EmailCredentialMappingMixin,
)
from xtr_security_two_factor.persistence.mapping.mapped_table import mapped_table


def test_the_mixin_has_no_table_of_its_own() -> None:
    with pytest.raises(UnmappedClassError):
        _ = mapped_table(EmailCredentialMappingMixin)


def test_it_declares_no_identifier_of_its_own() -> None:
    assert not hasattr(EmailCredentialMappingMixin, "_identifier")


def test_every_column_of_an_address_lands_on_the_class_it_is_mixed_into() -> None:
    table = mapped_table(AppEmailCredential)

    assert set(EMAIL_CREDENTIAL.values()) <= set(table.c.keys())
    assert "display_name" in table.c
