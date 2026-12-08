"""The columns of every table this package keeps a user's second factors in."""

from __future__ import annotations

from typing import cast

from sqlalchemy import BigInteger, Integer, MetaData, String, UniqueConstraint

from xtr_security_two_factor.persistence.mapping._tables import (
    BACKUP_CODE_COLUMNS,
    EMAIL_AUTH_CODE_COLUMNS,
    EMAIL_CREDENTIAL_COLUMNS,
    IDENTIFIER,
    TOTP_CREDENTIAL_COLUMNS,
    TRUSTED_DEVICE_COLUMNS,
    backup_code_table,
    email_auth_code_table,
    email_credential_table,
    totp_credential_table,
    trusted_device_table,
)
from xtr_security_two_factor.persistence.type.utc_datetime import UtcDateTime


def _length(column: object) -> int | None:
    """Return how long a string column may be."""
    return cast("String", column).length


def test_every_table_is_named_under_the_prefix() -> None:
    metadata = MetaData()

    names = {
        totp_credential_table(metadata, "mfa_").name,
        backup_code_table(metadata, "mfa_").name,
        trusted_device_table(metadata, "mfa_").name,
        email_credential_table(metadata, "mfa_").name,
        email_auth_code_table(metadata, "mfa_").name,
    }

    assert names == {
        "mfa_totp_credential",
        "mfa_backup_code",
        "mfa_trusted_device",
        "mfa_email_credential",
        "mfa_email_auth_code",
    }


def test_every_shipped_table_finds_its_rows_by_their_identifier() -> None:
    metadata = MetaData()

    for table in (
        totp_credential_table(metadata, ""),
        backup_code_table(metadata, ""),
        trusted_device_table(metadata, ""),
        email_credential_table(metadata, ""),
        email_auth_code_table(metadata, ""),
    ):
        assert table.c["identifier"].primary_key is True
        assert _length(table.c["identifier"].type) == IDENTIFIER


def test_an_enrolment_table_keeps_one_confirmed_and_one_begun_per_user_and_realm() -> None:
    table = totp_credential_table(MetaData(), "two_factor_")

    unique = [
        constraint for constraint in table.constraints if isinstance(constraint, UniqueConstraint)
    ]

    assert [[column.name for column in constraint.columns] for constraint in unique] == [
        ["realm", "user_identifier", "confirmed"],
    ]


def test_an_enrolment_table_holds_what_an_enrolment_is() -> None:
    table = totp_credential_table(MetaData(), "two_factor_")

    assert [column.name for column in table.columns] == [
        "identifier",
        "realm",
        "user_identifier",
        "secret",
        "algorithm",
        "digits",
        "period",
        "created_at",
        "confirmed",
        "confirmed_at",
        "last_used_time_step",
        "last_used_at",
    ]
    assert isinstance(table.c["digits"].type, Integer)
    assert isinstance(table.c["last_used_time_step"].type, BigInteger)
    assert isinstance(table.c["created_at"].type, UtcDateTime)
    assert table.c["confirmed_at"].nullable is True
    assert table.c["secret"].nullable is False


def test_a_backup_code_table_is_indexed_by_user() -> None:
    table = backup_code_table(MetaData(), "two_factor_")

    indexed = {index.name: [column.name for column in index.columns] for index in table.indexes}

    assert indexed == {"ix_two_factor_backup_code_user": ["realm", "user_identifier"]}
    assert table.c["used_at"].nullable is True


def test_a_trusted_device_table_is_indexed_by_user_and_by_the_end_of_the_trust() -> None:
    table = trusted_device_table(MetaData(), "two_factor_")

    indexed = {index.name: [column.name for column in index.columns] for index in table.indexes}

    assert indexed == {
        "ix_two_factor_trusted_device_user": ["realm", "user_identifier"],
        "ix_two_factor_trusted_device_expires_at": ["expires_at"],
    }
    assert table.c["previous_token_hash"].nullable is True
    assert table.c["label"].nullable is True


def test_an_address_table_keeps_one_confirmed_and_one_begun_per_user_and_realm() -> None:
    table = email_credential_table(MetaData(), "two_factor_")

    unique = [
        constraint for constraint in table.constraints if isinstance(constraint, UniqueConstraint)
    ]

    assert [[column.name for column in constraint.columns] for constraint in unique] == [
        ["realm", "user_identifier", "confirmed"],
    ]
    assert _length(table.c["recipient"].type) == 254
    assert table.c["confirmed_at"].nullable is True


def test_an_emailed_code_table_is_indexed_the_way_a_live_code_is_looked_for() -> None:
    table = email_auth_code_table(MetaData(), "two_factor_")

    indexed = {index.name: [column.name for column in index.columns] for index in table.indexes}

    assert indexed == {
        "ix_two_factor_email_auth_code_user": ["realm", "user_identifier", "purpose", "used_at"],
    }
    assert [column.name for column in table.columns] == [
        "identifier",
        "realm",
        "user_identifier",
        "credential_identifier",
        "purpose",
        "code_hash",
        "sent_at",
        "expires_at",
        "attempts",
        "used_at",
    ]
    assert isinstance(table.c["attempts"].type, Integer)
    assert table.c["used_at"].nullable is True


def test_each_description_builds_a_column_of_its_own_every_time() -> None:
    for described in (
        *TOTP_CREDENTIAL_COLUMNS,
        *BACKUP_CODE_COLUMNS,
        *TRUSTED_DEVICE_COLUMNS,
        *EMAIL_CREDENTIAL_COLUMNS,
        *EMAIL_AUTH_CODE_COLUMNS,
    ):
        assert described.for_table() is not described.for_table()
