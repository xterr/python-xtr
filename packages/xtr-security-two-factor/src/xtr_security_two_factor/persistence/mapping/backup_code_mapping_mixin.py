"""The columns an application's own backup code class inherits."""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 — read at runtime by the ORM

from sqlalchemy.orm import Mapped  # noqa: TC002 — read at runtime by the ORM

from ._tables import (
    CODE_HASH_COLUMN,
    CREATED_AT_COLUMN,
    REALM_COLUMN,
    USED_AT_COLUMN,
    USER_IDENTIFIER_COLUMN,
)

__all__ = ["BackupCodeMappingMixin"]


class BackupCodeMappingMixin:
    """Declares a backup code's columns, and nothing about its table.

    What an application mixes into its own backup code class so the package's
    columns come along. It has no table and no identifier of its own on
    purpose: which column identifies a code is the application's to choose.

    An application's class is then its own three parts: this mixin for the
    columns,
    :class:`~xtr_security_two_factor.model.abstract_backup_code.AbstractBackupCode`
    for the behaviour, and its declarative base for the mapping::

        class AppBackupCode(BackupCodeMappingMixin, AbstractBackupCode, Base):
            __tablename__ = "app_backup_code"

            _identifier = mapped_column("identifier", String(64), primary_key=True)

    Every column lands on the private attribute the model already keeps the
    value in, so a row read back is the model it was written from.
    """

    _realm: Mapped[str] = REALM_COLUMN.for_class()
    _user_identifier: Mapped[str] = USER_IDENTIFIER_COLUMN.for_class()
    _code_hash: Mapped[str] = CODE_HASH_COLUMN.for_class()
    _created_at: Mapped[datetime] = CREATED_AT_COLUMN.for_class()
    _used_at: Mapped[datetime | None] = USED_AT_COLUMN.for_class()
