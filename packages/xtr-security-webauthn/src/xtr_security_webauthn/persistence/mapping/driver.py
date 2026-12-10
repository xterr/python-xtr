"""The tables a stored deployment gets, and the shipped models mapped onto them."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_orm import MappingDriver, ModelMapping

from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError
from xtr_security_webauthn.model.credential_record import CredentialRecord
from xtr_security_webauthn.model.user_entity import UserEntity

from ._fields import CREDENTIAL_RECORD, USER_ENTITY
from ._tables import credential_record_table, user_entity_table

if TYPE_CHECKING:
    from xtr_security_webauthn.model.abstract_credential_record import AbstractCredentialRecord
    from xtr_security_webauthn.model.abstract_user_entity import AbstractUserEntity

__all__ = ["Driver"]


@final
class Driver(MappingDriver):
    """Builds this package's tables and maps the shipped models onto them.

    One table per stored model, each named under the prefix the deployment
    chose: ``{prefix}credential_record`` and ``{prefix}user_entity``. A
    table is built only where the shipped class is the one configured for its
    model: an application bringing its own class maps that class's table
    itself — with the model's mapping mixin for the columns — and the driver
    leaves the shipped table out.

    No table points at another, nor at the application's users: the package
    cannot know the users' table, and an application wanting a foreign key
    maps the model itself and adds it.

    The skeleton underneath — the idempotent load, the registry of the
    driver's own that :meth:`_dispose` takes back, and the
    one-deployment-per-process refusal, raised as this package's own
    :class:`InvalidConfigurationError` — is :class:`~xtr_orm.MappingDriver`'s;
    this only names this package's models, tables and fields.
    """

    __slots__ = ()

    def __init__(
        self,
        table_prefix: str = "webauthn_",
        *,
        credential_record_class: type[AbstractCredentialRecord] = CredentialRecord,
        user_entity_class: type[AbstractUserEntity] = UserEntity,
    ) -> None:
        """Build the tables of a deployment keeping these classes, under ``table_prefix``.

        Args:
            table_prefix: What every table name starts with.
            credential_record_class: The class a credential record row is.
            user_entity_class: The class a user entity row is.
        """
        super().__init__(
            table_prefix,
            (
                ModelMapping(
                    CredentialRecord,
                    credential_record_class,
                    f"{table_prefix}credential_record",
                    credential_record_table,
                    CREDENTIAL_RECORD,
                ),
                ModelMapping(
                    UserEntity,
                    user_entity_class,
                    f"{table_prefix}user_entity",
                    user_entity_table,
                    USER_ENTITY,
                ),
            ),
            refusal=InvalidConfigurationError,
        )
