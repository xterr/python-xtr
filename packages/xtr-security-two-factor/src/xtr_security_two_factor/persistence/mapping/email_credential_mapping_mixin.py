"""The columns an application's own email address class inherits."""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 — read at runtime by the ORM

from sqlalchemy.orm import Mapped  # noqa: TC002 — read at runtime by the ORM

from ._tables import (
    CONFIRMED_AT_COLUMN,
    CONFIRMED_COLUMN,
    CREATED_AT_COLUMN,
    LAST_USED_AT_COLUMN,
    REALM_COLUMN,
    RECIPIENT_COLUMN,
    USER_IDENTIFIER_COLUMN,
)

__all__ = ["EmailCredentialMappingMixin"]


class EmailCredentialMappingMixin:
    """Declares an email address's columns, and nothing about its table.

    What an application mixes into its own address class so the package's
    columns come along. It has no table and no identifier of its own on
    purpose: which column identifies an address is the application's to
    choose.

    An application's class is then its own three parts: this mixin for the
    columns,
    :class:`~xtr_security_two_factor.model.abstract_email_credential.AbstractEmailCredential`
    for the behaviour, and its declarative base for the mapping::

        class AppEmailCredential(EmailCredentialMappingMixin, AbstractEmailCredential, Base):
            __tablename__ = "app_email_credential"
            __table_args__ = (UniqueConstraint("realm", "user_identifier", "confirmed"),)

            _identifier = mapped_column("identifier", String(64), primary_key=True)

    A user has one confirmed address per realm and one begun, and the unique
    key over ``realm``, ``user_identifier`` and ``confirmed`` is what holds
    that against two addresses begun at once: the table the package ships
    carries one, and an application's own table declares it, as above.

    Every column lands on the private attribute the model already keeps the
    value in, so a row read back is the model it was written from.
    """

    _realm: Mapped[str] = REALM_COLUMN.for_class()
    _user_identifier: Mapped[str] = USER_IDENTIFIER_COLUMN.for_class()
    _recipient: Mapped[str] = RECIPIENT_COLUMN.for_class()
    _created_at: Mapped[datetime] = CREATED_AT_COLUMN.for_class()
    _confirmed: Mapped[bool] = CONFIRMED_COLUMN.for_class()
    _confirmed_at: Mapped[datetime | None] = CONFIRMED_AT_COLUMN.for_class()
    _last_used_at: Mapped[datetime | None] = LAST_USED_AT_COLUMN.for_class()
