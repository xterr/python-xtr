"""The columns an application's own emailed code class inherits."""

from __future__ import annotations

import pytest
from sqlalchemy.orm.exc import UnmappedClassError

from tests.support.app_models import AppEmailAuthCode
from xtr_security_two_factor.persistence.mapping._fields import EMAIL_AUTH_CODE
from xtr_security_two_factor.persistence.mapping.email_auth_code_mapping_mixin import (
    EmailAuthCodeMappingMixin,
)
from xtr_security_two_factor.persistence.mapping.mapped_table import mapped_table


def test_the_mixin_has_no_table_of_its_own() -> None:
    with pytest.raises(UnmappedClassError):
        _ = mapped_table(EmailAuthCodeMappingMixin)


def test_it_declares_no_identifier_of_its_own() -> None:
    assert not hasattr(EmailAuthCodeMappingMixin, "_identifier")


def test_every_column_of_a_code_lands_on_the_class_it_is_mixed_into() -> None:
    table = mapped_table(AppEmailAuthCode)

    assert set(EMAIL_AUTH_CODE.values()) <= set(table.c.keys())
    assert "template" in table.c
