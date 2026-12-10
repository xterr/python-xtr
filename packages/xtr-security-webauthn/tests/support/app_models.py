"""An application's own record and entity classes, mapped on its own declarative base.

An application that needs columns of its own on a credential record or a user
entity writes the class itself, maps it with its own base and the model's
mapping mixin, and names it in the configuration. Each class here carries one
column of the application's own, so the tests prove the package adds nothing to
a class it does not own, and each declares the keys the shipped table carries.

The classes carry the suppressions an application's own class carries: a
declarative base brings a constructor the model's own replaces
(``reportUnsafeMultipleInheritance``), and the mixin and the class map columns
onto the attributes the model already declares
(``reportIncompatibleVariableOverride``).
"""

from __future__ import annotations

from typing import final

from sqlalchemy import Integer, LargeBinary, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from xtr_security_webauthn.model.abstract_credential_record import AbstractCredentialRecord
from xtr_security_webauthn.model.abstract_user_entity import AbstractUserEntity
from xtr_security_webauthn.persistence.mapping.credential_record_mapping_mixin import (
    CredentialRecordMappingMixin,
)
from xtr_security_webauthn.persistence.mapping.user_entity_mapping_mixin import (
    UserEntityMappingMixin,
)

__all__ = ["AppBase", "AppCredentialRecord", "AppUserEntity"]


class AppBase(DeclarativeBase):
    """The declarative base an application with no ORM framework of its own has."""


@final
class AppCredentialRecord(  # pyright: ignore[reportUnsafeMultipleInheritance, reportIncompatibleVariableOverride]
    CredentialRecordMappingMixin,
    AbstractCredentialRecord,
    AppBase,
):
    """An application's record, keyed by a number of its own, naming the device it lives on."""

    __tablename__ = "app_credential_record"

    row: Mapped[int] = mapped_column("row", Integer, primary_key=True, autoincrement=True)
    _credential_id_digest: Mapped[str] = mapped_column(  # pyright: ignore[reportIncompatibleVariableOverride]
        "credential_id_digest", String(43), unique=True, nullable=False
    )
    device_name: Mapped[str | None] = mapped_column("device_name", String(64), nullable=True)


@final
class AppUserEntity(  # pyright: ignore[reportUnsafeMultipleInheritance, reportIncompatibleVariableOverride]
    UserEntityMappingMixin,
    AbstractUserEntity,
    AppBase,
):
    """An application's user entity, naming the user's locale."""

    __tablename__ = "app_user_entity"
    __table_args__ = (UniqueConstraint("realm", "user_identifier"),)  # pyright: ignore[reportAny] -- the declarative base types its table arguments loosely

    _user_handle: Mapped[bytes] = mapped_column(  # pyright: ignore[reportIncompatibleVariableOverride]
        "user_handle", LargeBinary(64), primary_key=True
    )
    locale: Mapped[str | None] = mapped_column("locale", String(16), nullable=True)
