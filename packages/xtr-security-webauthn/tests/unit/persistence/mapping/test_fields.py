"""Which column of a table each attribute of a model is kept in."""

from __future__ import annotations

from sqlalchemy import MetaData
from xtr_orm import columns

from xtr_security_webauthn.persistence.mapping._fields import (
    CREDENTIAL_RECORD,
    USER_ENTITY,
)
from xtr_security_webauthn.persistence.mapping._tables import credential_record_table


def test_a_record_is_found_by_its_digest_beside_the_described_columns() -> None:
    assert CREDENTIAL_RECORD["_credential_id_digest"] == "credential_id_digest"
    assert CREDENTIAL_RECORD["_credential_id"] == "credential_id"
    assert CREDENTIAL_RECORD["_label"] == "label"


def test_an_entity_is_found_by_its_handle_beside_the_described_columns() -> None:
    assert USER_ENTITY["_user_handle"] == "user_handle"
    assert USER_ENTITY["_user_identifier"] == "user_identifier"


def test_each_attribute_is_paired_with_its_column_of_the_table() -> None:
    table = credential_record_table(MetaData(), "webauthn_")

    paired = columns(table, CREDENTIAL_RECORD)

    assert paired["_usage_count"] is table.c["usage_count"]
    assert set(paired) == set(CREDENTIAL_RECORD)
