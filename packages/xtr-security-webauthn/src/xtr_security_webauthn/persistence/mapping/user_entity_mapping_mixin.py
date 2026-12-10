"""The columns an application's own user entity class inherits."""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 -- read at runtime by the ORM

from sqlalchemy.orm import Mapped  # noqa: TC002 -- read at runtime by the ORM

from ._tables import (
    CREATED_AT_COLUMN,
    DISPLAY_NAME_COLUMN,
    REALM_COLUMN,
    USER_IDENTIFIER_COLUMN,
)

__all__ = ["UserEntityMappingMixin"]


class UserEntityMappingMixin:
    """Declares a user entity's columns, and nothing about its table.

    What an application mixes into its own entity class so the package's
    columns come along. It has no table and no key of its own on purpose: the
    stored repository finds an entity by its handle, in a column named
    ``user_handle``, which the application declares — as its primary key, or
    a unique column beside a key of its own.

    An application's class is then its own three parts: this mixin for the
    columns,
    :class:`~xtr_security_webauthn.model.abstract_user_entity.AbstractUserEntity`
    for the behaviour, and its declarative base for the mapping::

        class AppUserEntity(UserEntityMappingMixin, AbstractUserEntity, Base):
            __tablename__ = "app_user_entity"
            __table_args__ = (UniqueConstraint("realm", "user_identifier"),)

            _user_handle = mapped_column("user_handle", LargeBinary(64), primary_key=True)

    A user has one entity per realm, and the unique key over ``realm`` and
    ``user_identifier`` is what holds that against two first registrations at
    once: the table the package ships carries one, and an application's own
    table declares it, as above.
    """

    _realm: Mapped[str] = REALM_COLUMN.for_class()
    _user_identifier: Mapped[str] = USER_IDENTIFIER_COLUMN.for_class()
    _display_name: Mapped[str] = DISPLAY_NAME_COLUMN.for_class()
    _created_at: Mapped[datetime] = CREATED_AT_COLUMN.for_class()
