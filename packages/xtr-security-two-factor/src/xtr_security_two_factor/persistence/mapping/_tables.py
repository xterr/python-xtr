"""The columns of every table this package keeps a user's second factors in.

Each model's columns are described once, here, and built twice: into the table
this package ships and onto the class an application maps itself, through that
model's mapping mixin. The two cannot share the objects — a column belongs to
one table — so each asks the description for its own.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, final

from sqlalchemy import BigInteger, Boolean, Column, Index, Integer, String, Table, UniqueConstraint
from sqlalchemy.orm import mapped_column

from xtr_security_two_factor.persistence.type.utc_datetime import UtcDateTime

if TYPE_CHECKING:
    from sqlalchemy import MetaData
    from sqlalchemy.orm import MappedColumn
    from sqlalchemy.types import TypeEngine

__all__ = [
    "BACKUP_CODE_COLUMNS",
    "EMAIL_AUTH_CODE_COLUMNS",
    "EMAIL_CREDENTIAL_COLUMNS",
    "IDENTIFIER",
    "TOTP_CREDENTIAL_COLUMNS",
    "TRUSTED_DEVICE_COLUMNS",
    "backup_code_table",
    "email_auth_code_table",
    "email_credential_table",
    "totp_credential_table",
    "trusted_device_table",
]

IDENTIFIER: Final = 64
"""How long an identifier may be: the one an enrolment, a code or a browser is stored under."""

_NAME: Final = 128
"""How long a realm's and a firewall's name may be."""

_USER: Final = 255
"""How long a user identifier may be: an email address fits."""

_TEXT: Final = 255
"""How long a stored secret, hash or label may be: room for a slower hash later."""

_ALGORITHM: Final = 16
"""How long the name of the hash a code is computed with may be."""

_ADDRESS: Final = 254
"""How long an email address may be: the most a mail path carries (RFC 5321)."""

_PURPOSE: Final = 16
"""How long the name of what an emailed code was sent for may be."""


@final
@dataclass(frozen=True, slots=True)
class _Described[ValueT]:
    """One column a model is kept in, and how to build it.

    Two kinds of class are stored through these: the one this package ships,
    whose table it builds itself, and the one an application writes on its
    own declarative base. Both get the same column — same name, same type,
    same nullability — from this one description, and each gets it as its own
    object, because a column belongs to a single table.
    """

    attribute: str
    """The private attribute of the model the value is kept in."""

    name: str
    """What the column is called, in either table."""

    type: TypeEngine[ValueT]
    """What the column holds. Shared: a column type belongs to no table."""

    nullable: bool
    """Whether the column may be left empty."""

    def for_table(self) -> Column[ValueT]:
        """Return this column for a table this package builds itself."""
        return Column(self.name, self.type, nullable=self.nullable)

    def for_class(self) -> MappedColumn[ValueT]:
        """Return this column for a class an application maps declaratively."""
        return mapped_column(self.name, self.type, nullable=self.nullable)


REALM_COLUMN: Final = _Described("_realm", "realm", String(_NAME), nullable=False)
"""The realm a user's second factors are kept under."""

USER_IDENTIFIER_COLUMN: Final = _Described(
    "_user_identifier",
    "user_identifier",
    String(_USER),
    nullable=False,
)
"""The user a second factor belongs to."""

CREATED_AT_COLUMN: Final = _Described("_created_at", "created_at", UtcDateTime(), nullable=False)
"""When an enrolment began, a code was issued, a browser was trusted."""

LAST_USED_AT_COLUMN: Final = _Described(
    "_last_used_at",
    "last_used_at",
    UtcDateTime(),
    nullable=True,
)
"""When a code was last accepted, a validator last changed."""

SECRET_COLUMN: Final = _Described("_secret", "secret", String(_TEXT), nullable=False)
"""An authenticator app's secret, encrypted."""

ALGORITHM_COLUMN: Final = _Described("_algorithm", "algorithm", String(_ALGORITHM), nullable=False)
"""The hash an authenticator app's codes are computed with."""

DIGITS_COLUMN: Final = _Described("_digits", "digits", Integer(), nullable=False)
"""How many digits an authenticator app's code has."""

PERIOD_COLUMN: Final = _Described("_period", "period", Integer(), nullable=False)
"""How many seconds an authenticator app's code lasts."""

CONFIRMED_AT_COLUMN: Final = _Described(
    "_confirmed_at",
    "confirmed_at",
    UtcDateTime(),
    nullable=True,
)
"""When the user proved the app with a code; empty until then."""

CONFIRMED_COLUMN: Final = _Described("_confirmed", "confirmed", Boolean(), nullable=False)
"""Whether the enrolment is the user's confirmed one, or the one begun and not confirmed yet."""

LAST_USED_TIME_STEP_COLUMN: Final = _Described(
    "_last_used_time_step",
    "last_used_time_step",
    BigInteger(),
    nullable=True,
)
"""The time step the last accepted code belonged to: what a claim is decided against."""

CODE_HASH_COLUMN: Final = _Described("_code_hash", "code_hash", String(_TEXT), nullable=False)
"""A backup code's hash; the code itself is never kept."""

USED_AT_COLUMN: Final = _Described("_used_at", "used_at", UtcDateTime(), nullable=True)
"""When a backup code was spent; empty while it can be."""

FIREWALL_COLUMN: Final = _Described("_firewall", "firewall", String(_NAME), nullable=False)
"""The firewall a browser was trusted on."""

TOKEN_HASH_COLUMN: Final = _Described("_token_hash", "token_hash", String(_TEXT), nullable=False)
"""The keyed hash of the validator a trusted browser holds."""

PREVIOUS_TOKEN_HASH_COLUMN: Final = _Described(
    "_previous_token_hash",
    "previous_token_hash",
    String(_TEXT),
    nullable=True,
)
"""The keyed hash of the validator the last change replaced."""

FACTOR_GENERATION_COLUMN: Final = _Described(
    "_factor_generation",
    "factor_generation",
    String(_TEXT),
    nullable=False,
)
"""The generation of the user's second factors a browser was trusted under."""

LABEL_COLUMN: Final = _Described("_label", "label", String(_TEXT), nullable=True)
"""What the user is shown for a trusted browser."""

EXPIRES_AT_COLUMN: Final = _Described("_expires_at", "expires_at", UtcDateTime(), nullable=False)
"""When a browser's trust ends, an emailed code ends."""

RECIPIENT_COLUMN: Final = _Described("_recipient", "recipient", String(_ADDRESS), nullable=False)
"""The email address codes are sent to, normalised."""

CREDENTIAL_IDENTIFIER_COLUMN: Final = _Described(
    "_credential_identifier",
    "credential_identifier",
    String(IDENTIFIER),
    nullable=False,
)
"""The stored address an emailed code was sent to: the only one it confirms."""

PURPOSE_COLUMN: Final = _Described("_purpose", "purpose", String(_PURPOSE), nullable=False)
"""What an emailed code was sent for: a sign-in or an enrolment."""

SENT_AT_COLUMN: Final = _Described("_sent_at", "sent_at", UtcDateTime(), nullable=False)
"""When an emailed code was sent."""

ATTEMPTS_COLUMN: Final = _Described("_attempts", "attempts", Integer(), nullable=False)
"""How many wrong codes were tried against an emailed one."""

TOTP_CREDENTIAL_COLUMNS: Final = (
    REALM_COLUMN,
    USER_IDENTIFIER_COLUMN,
    SECRET_COLUMN,
    ALGORITHM_COLUMN,
    DIGITS_COLUMN,
    PERIOD_COLUMN,
    CREATED_AT_COLUMN,
    CONFIRMED_COLUMN,
    CONFIRMED_AT_COLUMN,
    LAST_USED_TIME_STEP_COLUMN,
    LAST_USED_AT_COLUMN,
)
"""Every column an enrolment is kept in but its identifier, in the order declared."""

BACKUP_CODE_COLUMNS: Final = (
    REALM_COLUMN,
    USER_IDENTIFIER_COLUMN,
    CODE_HASH_COLUMN,
    CREATED_AT_COLUMN,
    USED_AT_COLUMN,
)
"""Every column a backup code is kept in but its identifier, in the order declared."""

TRUSTED_DEVICE_COLUMNS: Final = (
    REALM_COLUMN,
    USER_IDENTIFIER_COLUMN,
    FIREWALL_COLUMN,
    TOKEN_HASH_COLUMN,
    PREVIOUS_TOKEN_HASH_COLUMN,
    FACTOR_GENERATION_COLUMN,
    LABEL_COLUMN,
    CREATED_AT_COLUMN,
    EXPIRES_AT_COLUMN,
    LAST_USED_AT_COLUMN,
)
"""Every column a trusted browser is kept in but its identifier, in the order declared."""

EMAIL_CREDENTIAL_COLUMNS: Final = (
    REALM_COLUMN,
    USER_IDENTIFIER_COLUMN,
    RECIPIENT_COLUMN,
    CREATED_AT_COLUMN,
    CONFIRMED_COLUMN,
    CONFIRMED_AT_COLUMN,
    LAST_USED_AT_COLUMN,
)
"""Every column an email address is kept in but its identifier, in the order declared."""

EMAIL_AUTH_CODE_COLUMNS: Final = (
    REALM_COLUMN,
    USER_IDENTIFIER_COLUMN,
    CREDENTIAL_IDENTIFIER_COLUMN,
    PURPOSE_COLUMN,
    CODE_HASH_COLUMN,
    SENT_AT_COLUMN,
    EXPIRES_AT_COLUMN,
    ATTEMPTS_COLUMN,
    USED_AT_COLUMN,
)
"""Every column an emailed code is kept in but its identifier, in the order declared."""


def totp_credential_table(metadata: MetaData, prefix: str) -> Table:
    """Return the table the authenticator-app enrolments are kept in.

    One confirmed enrolment and one begun per user and realm, held by a
    unique key: two enrolments begun at once cannot both be kept, and a new
    app begun leaves the confirmed one in its row.
    """
    name = f"{prefix}totp_credential"
    return Table(
        name,
        metadata,
        _identifier(),
        *(column.for_table() for column in TOTP_CREDENTIAL_COLUMNS),
        UniqueConstraint("realm", "user_identifier", "confirmed", name=f"uq_{name}_user"),
    )


def backup_code_table(metadata: MetaData, prefix: str) -> Table:
    """Return the table the backup codes are kept in, one row per code."""
    name = f"{prefix}backup_code"
    return Table(
        name,
        metadata,
        _identifier(),
        *(column.for_table() for column in BACKUP_CODE_COLUMNS),
        Index(f"ix_{name}_user", "realm", "user_identifier"),
    )


def trusted_device_table(metadata: MetaData, prefix: str) -> Table:
    """Return the table the trusted browsers are kept in, found by the identifier a cookie carries.

    Indexed by user, for the listing and the forgetting of a user's browsers,
    and by the end of the trust, for the sweep.
    """
    name = f"{prefix}trusted_device"
    return Table(
        name,
        metadata,
        _identifier(),
        *(column.for_table() for column in TRUSTED_DEVICE_COLUMNS),
        Index(f"ix_{name}_user", "realm", "user_identifier"),
        Index(f"ix_{name}_expires_at", "expires_at"),
    )


def email_credential_table(metadata: MetaData, prefix: str) -> Table:
    """Return the table the email addresses codes are sent to are kept in.

    One confirmed address and one begun per user and realm, held by a unique
    key: two addresses begun at once cannot both be kept, and a new address
    begun leaves the confirmed one in its row.
    """
    name = f"{prefix}email_credential"
    return Table(
        name,
        metadata,
        _identifier(),
        *(column.for_table() for column in EMAIL_CREDENTIAL_COLUMNS),
        UniqueConstraint("realm", "user_identifier", "confirmed", name=f"uq_{name}_user"),
    )


def email_auth_code_table(metadata: MetaData, prefix: str) -> Table:
    """Return the table the codes sent by email are kept in, one row per code.

    Indexed the way a code is looked for: a user's live code for a purpose.
    """
    name = f"{prefix}email_auth_code"
    return Table(
        name,
        metadata,
        _identifier(),
        *(column.for_table() for column in EMAIL_AUTH_CODE_COLUMNS),
        Index(f"ix_{name}_user", "realm", "user_identifier", "purpose", "used_at"),
    )


def _identifier() -> Column[str]:
    """Return the column a shipped table's rows are found by: the primary key."""
    return Column("identifier", String(IDENTIFIER), primary_key=True)
