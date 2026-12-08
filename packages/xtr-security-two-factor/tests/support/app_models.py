"""An application's own classes for the stored models, mapped on its own declarative base.

An application that needs columns of its own on an enrolment, a code or a
trusted browser writes the class itself, maps it with its own base and the
model's mapping mixin, and names it in the configuration. Each class here
carries one column of the application's own, so the tests prove the package
adds nothing to a class it does not own, and the enrolment class declares the
unique key the shipped table carries.

The classes carry the suppressions an application's own class carries: a
declarative base brings a constructor the model's own replaces
(``reportUnsafeMultipleInheritance``), and the mixin and the class map columns
onto the attributes the model already declares
(``reportIncompatibleVariableOverride``).
"""

from __future__ import annotations

from typing import final

from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from xtr_security_two_factor.model.abstract_backup_code import AbstractBackupCode
from xtr_security_two_factor.model.abstract_email_auth_code import AbstractEmailAuthCode
from xtr_security_two_factor.model.abstract_email_credential import AbstractEmailCredential
from xtr_security_two_factor.model.abstract_totp_credential import AbstractTotpCredential
from xtr_security_two_factor.model.abstract_trusted_device import AbstractTrustedDevice
from xtr_security_two_factor.persistence.mapping.backup_code_mapping_mixin import (
    BackupCodeMappingMixin,
)
from xtr_security_two_factor.persistence.mapping.email_auth_code_mapping_mixin import (
    EmailAuthCodeMappingMixin,
)
from xtr_security_two_factor.persistence.mapping.email_credential_mapping_mixin import (
    EmailCredentialMappingMixin,
)
from xtr_security_two_factor.persistence.mapping.totp_credential_mapping_mixin import (
    TotpCredentialMappingMixin,
)
from xtr_security_two_factor.persistence.mapping.trusted_device_mapping_mixin import (
    TrustedDeviceMappingMixin,
)

__all__ = [
    "AppBackupCode",
    "AppBase",
    "AppEmailAuthCode",
    "AppEmailCredential",
    "AppTotpCredential",
    "AppTrustedDevice",
]


class AppBase(DeclarativeBase):
    """The declarative base an application with no ORM framework of its own has."""


@final
class AppTotpCredential(  # pyright: ignore[reportUnsafeMultipleInheritance, reportIncompatibleVariableOverride]
    TotpCredentialMappingMixin,
    AbstractTotpCredential,
    AppBase,
):
    """An application's enrolment, naming the device the app runs on."""

    __tablename__ = "app_totp_credential"
    __table_args__ = (UniqueConstraint("realm", "user_identifier", "confirmed"),)  # pyright: ignore[reportAny] -- the declarative base types its table arguments loosely

    _identifier: Mapped[str] = mapped_column(  # pyright: ignore[reportIncompatibleVariableOverride]
        "identifier",
        String(64),
        primary_key=True,
    )
    device_name: Mapped[str | None] = mapped_column("device_name", String(64), nullable=True)


@final
class AppBackupCode(  # pyright: ignore[reportUnsafeMultipleInheritance, reportIncompatibleVariableOverride]
    BackupCodeMappingMixin,
    AbstractBackupCode,
    AppBase,
):
    """An application's backup code, naming the batch it was issued in."""

    __tablename__ = "app_backup_code"

    _identifier: Mapped[str] = mapped_column(  # pyright: ignore[reportIncompatibleVariableOverride]
        "identifier",
        String(64),
        primary_key=True,
    )
    batch: Mapped[str | None] = mapped_column("batch", String(64), nullable=True)


@final
class AppTrustedDevice(  # pyright: ignore[reportUnsafeMultipleInheritance, reportIncompatibleVariableOverride]
    TrustedDeviceMappingMixin,
    AbstractTrustedDevice,
    AppBase,
):
    """An application's trusted browser, naming the country it was trusted from."""

    __tablename__ = "app_trusted_device"

    _identifier: Mapped[str] = mapped_column(  # pyright: ignore[reportIncompatibleVariableOverride]
        "identifier",
        String(64),
        primary_key=True,
    )
    country: Mapped[str | None] = mapped_column("country", String(2), nullable=True)


@final
class AppEmailCredential(  # pyright: ignore[reportUnsafeMultipleInheritance, reportIncompatibleVariableOverride]
    EmailCredentialMappingMixin,
    AbstractEmailCredential,
    AppBase,
):
    """An application's email address, naming who the mail is addressed to."""

    __tablename__ = "app_email_credential"
    __table_args__ = (UniqueConstraint("realm", "user_identifier", "confirmed"),)  # pyright: ignore[reportAny] -- the declarative base types its table arguments loosely

    _identifier: Mapped[str] = mapped_column(  # pyright: ignore[reportIncompatibleVariableOverride]
        "identifier",
        String(64),
        primary_key=True,
    )
    display_name: Mapped[str | None] = mapped_column("display_name", String(64), nullable=True)


@final
class AppEmailAuthCode(  # pyright: ignore[reportUnsafeMultipleInheritance, reportIncompatibleVariableOverride]
    EmailAuthCodeMappingMixin,
    AbstractEmailAuthCode,
    AppBase,
):
    """An application's emailed code, naming the template the email was written from."""

    __tablename__ = "app_email_auth_code"

    _identifier: Mapped[str] = mapped_column(  # pyright: ignore[reportIncompatibleVariableOverride]
        "identifier",
        String(64),
        primary_key=True,
    )
    template: Mapped[str | None] = mapped_column("template", String(64), nullable=True)
