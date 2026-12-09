"""The columns of every table this package keeps passkeys in."""

from __future__ import annotations

from sqlalchemy import LargeBinary, MetaData, UniqueConstraint

from xtr_security_webauthn.persistence.mapping._tables import (
    CREDENTIAL_RECORD_COLUMNS,
    USER_ENTITY_COLUMNS,
    credential_record_table,
    user_entity_table,
)
from xtr_security_webauthn.persistence.type.utc_datetime import UtcDateTime


def test_a_record_is_keyed_by_the_digest_of_its_credential_id() -> None:
    table = credential_record_table(MetaData(), "webauthn_")

    assert table.name == "webauthn_credential_record"
    assert [column.name for column in table.primary_key] == ["credential_id_digest"]


def test_a_records_credential_id_is_kept_whole_up_to_1023_bytes() -> None:
    column = credential_record_table(MetaData(), "webauthn_").c["credential_id"]

    assert isinstance(column.type, LargeBinary)
    assert column.type.length == 1023
    assert column.nullable is False


def test_a_users_records_are_found_by_an_index_on_the_handle() -> None:
    table = credential_record_table(MetaData(), "webauthn_")

    (index,) = table.indexes
    assert [column.name for column in index.columns] == ["user_handle"]


def test_the_sign_counter_and_the_use_count_are_big_integers() -> None:
    table = credential_record_table(MetaData(), "webauthn_")

    assert {table.c["sign_count"].type.python_type, table.c["usage_count"].type.python_type} == {
        int
    }
    assert str(table.c["sign_count"].type) == "BIGINT"
    assert str(table.c["usage_count"].type) == "BIGINT"


def test_an_entity_is_keyed_by_its_handle_and_unique_per_user_and_realm() -> None:
    table = user_entity_table(MetaData(), "webauthn_")

    assert table.name == "webauthn_user_entity"
    assert [column.name for column in table.primary_key] == ["user_handle"]
    (unique,) = (item for item in table.constraints if isinstance(item, UniqueConstraint))
    assert [column.name for column in unique.columns] == ["realm", "user_identifier"]


def test_the_instants_are_kept_in_utc() -> None:
    table = credential_record_table(MetaData(), "webauthn_")

    assert isinstance(table.c["created_at"].type, UtcDateTime)
    assert isinstance(table.c["last_used_at"].type, UtcDateTime)
    assert table.c["last_used_at"].nullable is True


def test_the_keys_are_left_out_of_the_descriptions() -> None:
    assert "credential_id_digest" not in {column.name for column in CREDENTIAL_RECORD_COLUMNS}
    assert "user_handle" not in {column.name for column in USER_ENTITY_COLUMNS}
