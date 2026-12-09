"""The columns an application's own credential record class inherits."""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 -- read at runtime by the ORM
from uuid import UUID  # noqa: TC003 -- read at runtime by the ORM

from sqlalchemy.orm import Mapped  # noqa: TC002 -- read at runtime by the ORM

from xtr_security_webauthn.attestation_type import (  # noqa: TC001 -- read at runtime by the ORM
    AttestationType,
)
from xtr_security_webauthn.authenticator_transport import (  # noqa: TC001 -- read at runtime by the ORM
    AuthenticatorTransport,
)

from ._tables import (
    AAGUID_COLUMN,
    ATTESTATION_FORMAT_COLUMN,
    ATTESTATION_TRUSTED_COLUMN,
    ATTESTATION_TYPE_COLUMN,
    BACKUP_ELIGIBLE_COLUMN,
    BACKUP_STATE_COLUMN,
    CREATED_AT_COLUMN,
    CREDENTIAL_ID_COLUMN,
    DISCOVERABLE_COLUMN,
    LABEL_COLUMN,
    LAST_CHALLENGE_DIGEST_COLUMN,
    LAST_USED_AT_COLUMN,
    PUBLIC_KEY_COLUMN,
    RP_ID_COLUMN,
    SIGN_COUNT_COLUMN,
    TRANSPORTS_COLUMN,
    TRUST_PATH_COLUMN,
    USAGE_COUNT_COLUMN,
    USER_HANDLE_COLUMN,
    UV_INITIALIZED_COLUMN,
)

__all__ = ["CredentialRecordMappingMixin"]


class CredentialRecordMappingMixin:
    """Declares a credential record's columns, and nothing about its table.

    What an application mixes into its own record class so the package's
    columns come along. It has no table and no key of its own on purpose:
    the stored repository finds a record by the digest of its credential id,
    in a column named ``credential_id_digest``, which the application declares
    — as its primary key on a base of its own, or a unique column beside an
    existing key on a base that already has one. The record computes the
    digest itself; the column only has to hold it.

    An application's class is then its own three parts: this mixin for the
    columns,
    :class:`~xtr_security_webauthn.model.abstract_credential_record.AbstractCredentialRecord`
    for the behaviour, and its declarative base for the mapping::

        class AppCredentialRecord(
            CredentialRecordMappingMixin, AbstractCredentialRecord, Base
        ):
            __tablename__ = "app_credential_record"

            _credential_id_digest = mapped_column(
                "credential_id_digest", String(43), primary_key=True
            )
            device_name = mapped_column("device_name", String(64), nullable=True)

    Every column lands on the private attribute the model already keeps the
    value in, so a row read back is the model it was written from and no
    conversion sits in between. The constructor is the model's own and a load
    never runs it: a stored record comes back with what was stored.
    """

    _credential_id: Mapped[bytes] = CREDENTIAL_ID_COLUMN.for_class()
    _user_handle: Mapped[bytes] = USER_HANDLE_COLUMN.for_class()
    _public_key: Mapped[bytes] = PUBLIC_KEY_COLUMN.for_class()
    _sign_count: Mapped[int] = SIGN_COUNT_COLUMN.for_class()
    _transports: Mapped[tuple[AuthenticatorTransport, ...]] = TRANSPORTS_COLUMN.for_class()
    _aaguid: Mapped[UUID] = AAGUID_COLUMN.for_class()
    _attestation_format: Mapped[str] = ATTESTATION_FORMAT_COLUMN.for_class()
    _attestation_type: Mapped[AttestationType] = ATTESTATION_TYPE_COLUMN.for_class()
    _attestation_trusted: Mapped[bool] = ATTESTATION_TRUSTED_COLUMN.for_class()
    _trust_path: Mapped[tuple[bytes, ...]] = TRUST_PATH_COLUMN.for_class()
    _backup_eligible: Mapped[bool] = BACKUP_ELIGIBLE_COLUMN.for_class()
    _backup_state: Mapped[bool] = BACKUP_STATE_COLUMN.for_class()
    _uv_initialized: Mapped[bool] = UV_INITIALIZED_COLUMN.for_class()
    _discoverable: Mapped[bool | None] = DISCOVERABLE_COLUMN.for_class()
    _rp_id: Mapped[str | None] = RP_ID_COLUMN.for_class()
    _label: Mapped[str] = LABEL_COLUMN.for_class()
    _created_at: Mapped[datetime] = CREATED_AT_COLUMN.for_class()
    _last_used_at: Mapped[datetime | None] = LAST_USED_AT_COLUMN.for_class()
    _usage_count: Mapped[int] = USAGE_COUNT_COLUMN.for_class()
    _last_challenge_digest: Mapped[str | None] = LAST_CHALLENGE_DIGEST_COLUMN.for_class()
