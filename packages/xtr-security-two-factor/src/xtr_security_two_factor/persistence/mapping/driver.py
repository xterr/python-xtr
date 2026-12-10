"""The tables a stored deployment gets, and the shipped models mapped onto them."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_orm import MappingDriver, ModelMapping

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
)
from ._tables import (
    backup_code_table,
    email_auth_code_table,
    email_credential_table,
    totp_credential_table,
    trusted_device_table,
)

if TYPE_CHECKING:
    from xtr_security_two_factor.model.abstract_backup_code import AbstractBackupCode
    from xtr_security_two_factor.model.abstract_email_auth_code import AbstractEmailAuthCode
    from xtr_security_two_factor.model.abstract_email_credential import AbstractEmailCredential
    from xtr_security_two_factor.model.abstract_totp_credential import AbstractTotpCredential
    from xtr_security_two_factor.model.abstract_trusted_device import AbstractTrustedDevice

__all__ = ["Driver"]


@final
class Driver(MappingDriver):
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

    The skeleton underneath — the idempotent load, the registry of the
    driver's own that :meth:`_dispose` takes back, and the
    one-deployment-per-process refusal, raised as this package's own
    :class:`InvalidArgumentError` — is :class:`~xtr_orm.MappingDriver`'s;
    this only names this package's models, tables and fields.
    """

    __slots__ = ()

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
            totp_credential_class: The class an enrolment row is, or `None`
                when the deployment keeps no enrolment.
            backup_code_class: The class a backup code row is, or `None`
                when the deployment keeps no backup code.
            trusted_device_class: The class a trusted browser row is, or
                `None` when the deployment keeps no trusted browser.
            email_credential_class: The class an email address row is, or
                `None` when the deployment sends no code by email.
            email_auth_code_class: The class an emailed code row is, or
                `None` when the deployment sends no code by email.
        """
        super().__init__(
            table_prefix,
            (
                ModelMapping(
                    TotpCredential,
                    totp_credential_class,
                    f"{table_prefix}totp_credential",
                    totp_credential_table,
                    TOTP_CREDENTIAL,
                ),
                ModelMapping(
                    BackupCode,
                    backup_code_class,
                    f"{table_prefix}backup_code",
                    backup_code_table,
                    BACKUP_CODE,
                ),
                ModelMapping(
                    TrustedDevice,
                    trusted_device_class,
                    f"{table_prefix}trusted_device",
                    trusted_device_table,
                    TRUSTED_DEVICE,
                ),
                ModelMapping(
                    EmailCredential,
                    email_credential_class,
                    f"{table_prefix}email_credential",
                    email_credential_table,
                    EMAIL_CREDENTIAL,
                ),
                ModelMapping(
                    EmailAuthCode,
                    email_auth_code_class,
                    f"{table_prefix}email_auth_code",
                    email_auth_code_table,
                    EMAIL_AUTH_CODE,
                ),
            ),
            refusal=InvalidArgumentError,
        )
