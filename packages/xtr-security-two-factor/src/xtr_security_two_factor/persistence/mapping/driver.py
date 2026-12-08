"""The tables a stored deployment gets, and the shipped models mapped onto them."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from sqlalchemy.orm import class_mapper, registry
from sqlalchemy.orm.exc import UnmappedClassError
from xtr_orm import MappingDriverInterface

from xtr_security_two_factor.exception.invalid_argument_error import InvalidArgumentError
from xtr_security_two_factor.model.backup_code import BackupCode
from xtr_security_two_factor.model.email_auth_code import EmailAuthCode
from xtr_security_two_factor.model.email_credential import EmailCredential
from xtr_security_two_factor.model.totp_credential import TotpCredential
from xtr_security_two_factor.model.trusted_device import TrustedDevice

from ._fields import (
    BACKUP_CODE,
    EMAIL_AUTH_CODE,
    EMAIL_CREDENTIAL,
    TOTP_CREDENTIAL,
    TRUSTED_DEVICE,
    columns,
)
from ._tables import (
    backup_code_table,
    email_auth_code_table,
    email_credential_table,
    totp_credential_table,
    trusted_device_table,
)
from .mapped_table import mapped_table

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from sqlalchemy import MetaData, Table

    from xtr_security_two_factor.model.abstract_backup_code import AbstractBackupCode
    from xtr_security_two_factor.model.abstract_email_auth_code import AbstractEmailAuthCode
    from xtr_security_two_factor.model.abstract_email_credential import AbstractEmailCredential
    from xtr_security_two_factor.model.abstract_totp_credential import AbstractTotpCredential
    from xtr_security_two_factor.model.abstract_trusted_device import AbstractTrustedDevice

__all__ = ["Driver"]


@final
class Driver(MappingDriverInterface):
    """Builds this package's tables and maps the shipped models onto them.

    One table per stored model, each named under the prefix the deployment
    chose: ``{prefix}totp_credential``, ``{prefix}backup_code``,
    ``{prefix}trusted_device``, ``{prefix}email_credential``,
    ``{prefix}email_auth_code``. A table is built only where the shipped
    class is the one configured for its model: an application bringing its
    own class maps that class's table itself — with the model's mapping mixin
    for the columns — and the driver leaves the shipped table out. A model the
    deployment keeps no record of at all is given no table either.

    No table points at another, nor at the application's users: the package
    cannot know the users' table, and an application wanting a foreign key
    maps the model itself and adds it.

    Both halves happen in :meth:`load_metadata` — the tables join the
    definitions it is handed, and the models are mapped against those very
    tables — because that is the one moment both are known: the definitions
    belong to the connection the application chose.

    The mapping goes into a registry of this driver's own, so :meth:`_dispose`
    takes back exactly what this driver installed and leaves an application's
    own classes mapped. One deployment per process: a second driver mapping a
    shipped model onto a different table is refused rather than silently
    losing to the first.
    """

    __slots__ = (
        "_backup_code_class",
        "_email_auth_code_class",
        "_email_credential_class",
        "_registry",
        "_table_prefix",
        "_totp_credential_class",
        "_trusted_device_class",
    )

    def __init__(  # noqa: PLR0913 -- one class per stored model, each named on its own
        self,
        table_prefix: str = "two_factor_",
        *,
        totp_credential_class: type[AbstractTotpCredential] | None = TotpCredential,
        backup_code_class: type[AbstractBackupCode] | None = BackupCode,
        trusted_device_class: type[AbstractTrustedDevice] | None = TrustedDevice,
        email_credential_class: type[AbstractEmailCredential] | None = EmailCredential,
        email_auth_code_class: type[AbstractEmailAuthCode] | None = EmailAuthCode,
    ) -> None:
        """Build the tables of a deployment keeping these classes, under ``table_prefix``.

        Args:
            table_prefix: What every table name starts with.
            totp_credential_class: The class an enrolment row is, or ``None``
                when the deployment keeps no enrolment.
            backup_code_class: The class a backup code row is, or ``None``
                when the deployment keeps no backup code.
            trusted_device_class: The class a trusted browser row is, or
                ``None`` when the deployment keeps no trusted browser.
            email_credential_class: The class an email address row is, or
                ``None`` when the deployment sends no code by email.
            email_auth_code_class: The class an emailed code row is, or
                ``None`` when the deployment sends no code by email.
        """
        self._table_prefix = table_prefix
        self._totp_credential_class = totp_credential_class
        self._backup_code_class = backup_code_class
        self._trusted_device_class = trusted_device_class
        self._email_credential_class = email_credential_class
        self._email_auth_code_class = email_auth_code_class
        self._registry = registry()

    @override
    def load_metadata(self, metadata: MetaData, /) -> tuple[str, ...]:
        """Add this deployment's tables to ``metadata``, and map the shipped models onto them.

        A table already there is left as it is, left out of the answer, and
        mapped against — so loading twice changes nothing and says so, and the
        repositories always work on the very tables the connection migrates.
        """
        known = set(metadata.tables)
        self._load(metadata)

        return tuple(name for name in metadata.tables if name not in known)

    def _dispose(self) -> None:  # pyright: ignore[reportUnusedFunction] — only a test run resets.
        """Unmap the models this driver mapped, and nothing else.

        Kept to itself because a process that builds one deployment never
        needs it: it is for a test run, which builds many. An application's
        own classes are mapped in a registry of their own and stay mapped. The
        registry is replaced rather than only emptied, so the one that held
        the mapping is let go of, and this driver can be loaded again.
        """
        self._registry.dispose()
        self._registry = registry()

    def _load(self, metadata: MetaData) -> None:
        """Build and map each table whose shipped class is the one configured."""
        prefix = self._table_prefix
        shipped: tuple[
            tuple[
                type[object],
                type[object] | None,
                str,
                Callable[[MetaData, str], Table],
                Mapping[str, str],
            ],
            ...,
        ] = (
            (
                TotpCredential,
                self._totp_credential_class,
                f"{prefix}totp_credential",
                totp_credential_table,
                TOTP_CREDENTIAL,
            ),
            (
                BackupCode,
                self._backup_code_class,
                f"{prefix}backup_code",
                backup_code_table,
                BACKUP_CODE,
            ),
            (
                TrustedDevice,
                self._trusted_device_class,
                f"{prefix}trusted_device",
                trusted_device_table,
                TRUSTED_DEVICE,
            ),
            (
                EmailCredential,
                self._email_credential_class,
                f"{prefix}email_credential",
                email_credential_table,
                EMAIL_CREDENTIAL,
            ),
            (
                EmailAuthCode,
                self._email_auth_code_class,
                f"{prefix}email_auth_code",
                email_auth_code_table,
                EMAIL_AUTH_CODE,
            ),
        )
        for model, configured, name, build, fields in shipped:
            if configured is not model:
                continue
            known = metadata.tables.get(name)
            table = build(metadata, prefix) if known is None else known
            self._map(model, table, fields)

    def _map(self, model: type[object], table: Table, fields: Mapping[str, str]) -> None:
        """Map ``model`` onto ``table``, unless it is mapped onto it already."""
        if self._mapped_onto(model, table):
            return
        _ = self._registry.map_imperatively(model, table, properties=columns(table, fields))

    def _mapped_onto(self, model: type[object], table: Table) -> bool:
        """Tell whether ``model`` is already mapped onto ``table``.

        Raises:
            InvalidArgumentError: When it is mapped onto a different one. The
                mapping lives on the class, so two deployments in one process
                cannot both have it; the first one built keeps it, and this
                says so instead of leaving the second to write through tables
                belonging to the first.
        """
        try:
            mapper = class_mapper(model)
        except UnmappedClassError:
            return False
        if mapper.local_table is table:
            return True

        raise InvalidArgumentError(
            f"{model.__name__} is already mapped onto {mapped_table(model).fullname!r}, so it "
            f"cannot also be mapped onto {table.fullname!r}; one deployment of this package per "
            "process.",
        )
