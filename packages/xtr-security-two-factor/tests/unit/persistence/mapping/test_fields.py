"""Which column of a table each attribute of a model is kept in."""

from __future__ import annotations

from sqlalchemy import MetaData

from xtr_security_two_factor.persistence.mapping._fields import (
    BACKUP_CODE,
    TOTP_CREDENTIAL,
    TRUSTED_DEVICE,
    columns,
)
from xtr_security_two_factor.persistence.mapping._tables import totp_credential_table


def test_every_shipped_model_is_found_by_its_identifier() -> None:
    for fields in (TOTP_CREDENTIAL, BACKUP_CODE, TRUSTED_DEVICE):
        assert fields["_identifier"] == "identifier"


def test_every_attribute_lands_on_the_column_named_after_it() -> None:
    for fields in (TOTP_CREDENTIAL, BACKUP_CODE, TRUSTED_DEVICE):
        assert all(attribute == f"_{column}" for attribute, column in fields.items())


def test_each_attribute_is_handed_the_column_of_the_table() -> None:
    table = totp_credential_table(MetaData(), "two_factor_")

    properties = columns(table, TOTP_CREDENTIAL)

    assert properties["_secret"] is table.c["secret"]
    assert set(properties) == set(TOTP_CREDENTIAL)
