"""The table a model was mapped to, which is where its columns are named."""

from __future__ import annotations

import pytest
from sqlalchemy import MetaData
from sqlalchemy.orm.exc import UnmappedClassError

from tests.support.app_models import AppTotpCredential
from tests.support.orm import orm_driver
from xtr_security_two_factor.model.totp_credential import TotpCredential
from xtr_security_two_factor.persistence.mapping.mapped_table import mapped_table


def test_a_shipped_model_is_found_on_the_table_the_driver_built() -> None:
    driver = orm_driver()
    metadata = MetaData()
    try:
        _ = driver.load_metadata(metadata)

        assert mapped_table(TotpCredential) is metadata.tables["two_factor_totp_credential"]
    finally:
        driver._dispose()


def test_an_applications_class_is_found_on_the_table_it_mapped() -> None:
    assert mapped_table(AppTotpCredential).name == "app_totp_credential"


def test_a_model_nothing_mapped_is_refused() -> None:
    with pytest.raises(UnmappedClassError):
        _ = mapped_table(TotpCredential)
