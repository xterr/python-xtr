"""The table a model was mapped to, which is where its columns are named."""

from __future__ import annotations

import pytest
from sqlalchemy.orm.exc import UnmappedClassError

from tests.support.app_models import AppUserEntity
from xtr_security_webauthn.persistence.mapping.mapped_table import mapped_table


def test_the_table_of_a_mapped_class_is_found() -> None:
    assert mapped_table(AppUserEntity).name == "app_user_entity"


def test_an_unmapped_class_has_none() -> None:
    with pytest.raises(UnmappedClassError):
        _ = mapped_table(object)
