"""The columns an application's own trusted browser class inherits."""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 — read at runtime by the ORM

from sqlalchemy.orm import Mapped  # noqa: TC002 — read at runtime by the ORM

from ._tables import (
    CREATED_AT_COLUMN,
    EXPIRES_AT_COLUMN,
    FACTOR_GENERATION_COLUMN,
    FIREWALL_COLUMN,
    LABEL_COLUMN,
    LAST_USED_AT_COLUMN,
    PREVIOUS_TOKEN_HASH_COLUMN,
    REALM_COLUMN,
    TOKEN_HASH_COLUMN,
    USER_IDENTIFIER_COLUMN,
)

__all__ = ["TrustedDeviceMappingMixin"]


class TrustedDeviceMappingMixin:
    """Declares a trusted browser's columns, and nothing about its table.

    What an application mixes into its own trusted browser class so the
    package's columns come along. It has no table and no identifier of its own
    on purpose: which column holds the identifier a cookie carries is the
    application's to choose.

    An application's class is then its own three parts: this mixin for the
    columns,
    :class:`~xtr_security_two_factor.model.abstract_trusted_device.AbstractTrustedDevice`
    for the behaviour, and its declarative base for the mapping::

        class AppTrustedDevice(TrustedDeviceMappingMixin, AbstractTrustedDevice, Base):
            __tablename__ = "app_trusted_device"

            _identifier = mapped_column("identifier", String(64), primary_key=True)

    Every column lands on the private attribute the model already keeps the
    value in, so a row read back is the model it was written from.
    """

    _realm: Mapped[str] = REALM_COLUMN.for_class()
    _user_identifier: Mapped[str] = USER_IDENTIFIER_COLUMN.for_class()
    _firewall: Mapped[str] = FIREWALL_COLUMN.for_class()
    _token_hash: Mapped[str] = TOKEN_HASH_COLUMN.for_class()
    _previous_token_hash: Mapped[str | None] = PREVIOUS_TOKEN_HASH_COLUMN.for_class()
    _factor_generation: Mapped[str] = FACTOR_GENERATION_COLUMN.for_class()
    _label: Mapped[str | None] = LABEL_COLUMN.for_class()
    _created_at: Mapped[datetime] = CREATED_AT_COLUMN.for_class()
    _expires_at: Mapped[datetime] = EXPIRES_AT_COLUMN.for_class()
    _last_used_at: Mapped[datetime | None] = LAST_USED_AT_COLUMN.for_class()
