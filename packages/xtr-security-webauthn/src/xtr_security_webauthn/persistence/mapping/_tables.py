"""The columns of every table this package keeps passkeys in.

Each model's columns are described once, here, and built twice: into the table
this package ships and onto the class an application maps itself, through that
model's mapping mixin. The two cannot share the objects — a column belongs to
one table — so each asks the description for its own.

A model's key is left out of its description: a shipped table keys its rows by
it, and an application's own class chooses its key itself — the same column as
its primary key, or a unique column beside a key of its own.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, cast, final

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    Enum,
    Index,
    LargeBinary,
    String,
    Table,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import mapped_column

from xtr_security_webauthn._label import MAX_LABEL_LENGTH
from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.persistence.type.transports import Transports
from xtr_security_webauthn.persistence.type.trust_path import TrustPath
from xtr_security_webauthn.persistence.type.utc_datetime import UtcDateTime
from xtr_security_webauthn.public_key_credential_user_entity import MAX_USER_HANDLE_LENGTH

if TYPE_CHECKING:
    from sqlalchemy import MetaData
    from sqlalchemy.orm import MappedColumn
    from sqlalchemy.types import TypeEngine

__all__ = [
    "CREDENTIAL_RECORD_COLUMNS",
    "DIGEST",
    "USER_ENTITY_COLUMNS",
    "credential_record_table",
    "user_entity_table",
]

DIGEST: Final = 43
"""How long a SHA-256 written as unpadded base64url is: a credential id's key, a challenge's."""

_CREDENTIAL_ID: Final = 1023
"""How long a credential id may be, as WebAuthn caps it."""

_NAME: Final = 128
"""How long a realm's name may be."""

_USER: Final = 255
"""How long a user identifier and a display name may be: an email address fits."""

_RP_ID: Final = 253
"""How long a relying party id may be: the longest domain name."""

_FORMAT: Final = 32
"""How long the name of an attestation statement's format may be."""


def _attestation_type_values(kind: object) -> list[str]:
    """Return what each attestation type is stored as: WebAuthn's name for it, not Python's."""
    del kind
    return [member.value for member in AttestationType]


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


CREDENTIAL_ID_COLUMN: Final = _Described(
    "_credential_id", "credential_id", LargeBinary(_CREDENTIAL_ID), nullable=False
)
"""The credential id, whole: compared beside its digest, and named back to the browser."""

USER_HANDLE_COLUMN: Final = _Described(
    "_user_handle", "user_handle", LargeBinary(MAX_USER_HANDLE_LENGTH), nullable=False
)
"""The handle of the user a passkey signs in."""

PUBLIC_KEY_COLUMN: Final = _Described("_public_key", "public_key", LargeBinary(), nullable=False)
"""The passkey's public key, a CBOR-encoded COSE key."""

SIGN_COUNT_COLUMN: Final = _Described("_sign_count", "sign_count", BigInteger(), nullable=False)
"""The signature counter last accepted: up to 2^32 - 1, more than an integer column holds."""

TRANSPORTS_COLUMN: Final = _Described("_transports", "transports", Transports(), nullable=False)
"""How the browser reached the authenticator when the passkey was made."""

AAGUID_COLUMN: Final = _Described("_aaguid", "aaguid", Uuid(), nullable=False)
"""The authenticator's model, all zeros when it did not say."""

ATTESTATION_FORMAT_COLUMN: Final = _Described(
    "_attestation_format", "attestation_format", String(_FORMAT), nullable=False
)
"""The format of the registration's attestation statement."""

ATTESTATION_TYPE_COLUMN: Final = _Described(
    "_attestation_type",
    "attestation_type",
    # The column hands back members of the enumeration it was built from; its
    # type annotations only say "text".
    cast(
        "TypeEngine[AttestationType]",
        Enum(
            AttestationType,
            native_enum=False,
            length=16,
            values_callable=_attestation_type_values,
        ),
    ),
    nullable=False,
)
"""What the registration's attestation proved, by WebAuthn's name for it."""

ATTESTATION_TRUSTED_COLUMN: Final = _Described(
    "_attestation_trusted", "attestation_trusted", Boolean(), nullable=False
)
"""Whether the attestation verified against a configured trust anchor."""

TRUST_PATH_COLUMN: Final = _Described("_trust_path", "trust_path", TrustPath(), nullable=False)
"""The attestation's certificates, leaf first."""

BACKUP_ELIGIBLE_COLUMN: Final = _Described(
    "_backup_eligible", "backup_eligible", Boolean(), nullable=False
)
"""Whether the passkey may be synced."""

BACKUP_STATE_COLUMN: Final = _Described("_backup_state", "backup_state", Boolean(), nullable=False)
"""Whether the passkey was synced when it was last used."""

UV_INITIALIZED_COLUMN: Final = _Described(
    "_uv_initialized", "uv_initialized", Boolean(), nullable=False
)
"""Whether the authenticator has verified its user for the passkey."""

DISCOVERABLE_COLUMN: Final = _Described("_discoverable", "discoverable", Boolean(), nullable=True)
"""Whether the authenticator keeps the passkey; empty when it did not say."""

RP_ID_COLUMN: Final = _Described("_rp_id", "rp_id", String(_RP_ID), nullable=True)
"""The relying party id the passkey was made for."""

LABEL_COLUMN: Final = _Described("_label", "label", String(MAX_LABEL_LENGTH), nullable=False)
"""The name the user gave the passkey, empty when none."""

CREATED_AT_COLUMN: Final = _Described("_created_at", "created_at", UtcDateTime(), nullable=False)
"""When a passkey was registered, a user entity made."""

LAST_USED_AT_COLUMN: Final = _Described(
    "_last_used_at", "last_used_at", UtcDateTime(), nullable=True
)
"""When the passkey last signed in."""

USAGE_COUNT_COLUMN: Final = _Described("_usage_count", "usage_count", BigInteger(), nullable=False)
"""How many sign-ins the passkey made: what recording one more compares on."""

LAST_CHALLENGE_DIGEST_COLUMN: Final = _Described(
    "_last_challenge_digest", "last_challenge_digest", String(DIGEST), nullable=True
)
"""The digest of the challenge last accepted: what a replayed one is refused by."""

REALM_COLUMN: Final = _Described("_realm", "realm", String(_NAME), nullable=False)
"""The realm a user signs in to."""

USER_IDENTIFIER_COLUMN: Final = _Described(
    "_user_identifier", "user_identifier", String(_USER), nullable=False
)
"""The identifier the firewall's user provider loads a user by."""

DISPLAY_NAME_COLUMN: Final = _Described(
    "_display_name", "display_name", String(_USER), nullable=False
)
"""The name a user was shown as when the entity was made."""

CREDENTIAL_RECORD_COLUMNS: Final = (
    CREDENTIAL_ID_COLUMN,
    USER_HANDLE_COLUMN,
    PUBLIC_KEY_COLUMN,
    SIGN_COUNT_COLUMN,
    TRANSPORTS_COLUMN,
    AAGUID_COLUMN,
    ATTESTATION_FORMAT_COLUMN,
    ATTESTATION_TYPE_COLUMN,
    ATTESTATION_TRUSTED_COLUMN,
    TRUST_PATH_COLUMN,
    BACKUP_ELIGIBLE_COLUMN,
    BACKUP_STATE_COLUMN,
    UV_INITIALIZED_COLUMN,
    DISCOVERABLE_COLUMN,
    RP_ID_COLUMN,
    LABEL_COLUMN,
    CREATED_AT_COLUMN,
    LAST_USED_AT_COLUMN,
    USAGE_COUNT_COLUMN,
    LAST_CHALLENGE_DIGEST_COLUMN,
)
"""Every column a credential record is kept in but its key, in the order declared."""

USER_ENTITY_COLUMNS: Final = (
    REALM_COLUMN,
    USER_IDENTIFIER_COLUMN,
    DISPLAY_NAME_COLUMN,
    CREATED_AT_COLUMN,
)
"""Every column a user entity is kept in but its key, in the order declared."""


def credential_record_table(metadata: MetaData, prefix: str) -> Table:
    """Return the table the credential records are kept in.

    Keyed by the digest of the credential id — the key the per-request lookup
    of a passkey session reads, and the one that refuses a second record of
    one id — with the id itself beside it, and a user's records found by an
    index on the handle.
    """
    name = f"{prefix}credential_record"
    return Table(
        name,
        metadata,
        Column("credential_id_digest", String(DIGEST), primary_key=True),
        *(column.for_table() for column in CREDENTIAL_RECORD_COLUMNS),
        Index(f"ix_{name}_user", "user_handle"),
    )


def user_entity_table(metadata: MetaData, prefix: str) -> Table:
    """Return the table the user entities are kept in.

    Keyed by the handle, with a unique key on the user within the realm: two
    first registrations of one user racing cannot both make an entity.
    """
    name = f"{prefix}user_entity"
    return Table(
        name,
        metadata,
        Column("user_handle", LargeBinary(MAX_USER_HANDLE_LENGTH), primary_key=True),
        *(column.for_table() for column in USER_ENTITY_COLUMNS),
        UniqueConstraint("realm", "user_identifier", name=f"uq_{name}_user"),
    )
