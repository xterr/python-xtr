"""The tables a stored deployment gets, and the shipped models mapped onto them."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from sqlalchemy.orm import class_mapper, registry
from sqlalchemy.orm.exc import UnmappedClassError
from xtr_orm import MappingDriverInterface

from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError
from xtr_security_webauthn.model.credential_record import CredentialRecord
from xtr_security_webauthn.model.user_entity import UserEntity

from ._fields import CREDENTIAL_RECORD, USER_ENTITY, columns
from ._tables import credential_record_table, user_entity_table
from .mapped_table import mapped_table

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from sqlalchemy import MetaData, Table

    from xtr_security_webauthn.model.abstract_credential_record import AbstractCredentialRecord
    from xtr_security_webauthn.model.abstract_user_entity import AbstractUserEntity

__all__ = ["Driver"]


@final
class Driver(MappingDriverInterface):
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

    __slots__ = ("_credential_record_class", "_registry", "_table_prefix", "_user_entity_class")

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
        self._table_prefix = table_prefix
        self._credential_record_class = credential_record_class
        self._user_entity_class = user_entity_class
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

    def _dispose(self) -> None:  # pyright: ignore[reportUnusedFunction] -- only a test run resets.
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
                type[object],
                str,
                Callable[[MetaData, str], Table],
                Mapping[str, str],
            ],
            ...,
        ] = (
            (
                CredentialRecord,
                self._credential_record_class,
                f"{prefix}credential_record",
                credential_record_table,
                CREDENTIAL_RECORD,
            ),
            (
                UserEntity,
                self._user_entity_class,
                f"{prefix}user_entity",
                user_entity_table,
                USER_ENTITY,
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
            InvalidConfigurationError: When it is mapped onto a different one.
                The mapping lives on the class, so two deployments in one
                process cannot both have it; the first one built keeps it, and
                this says so instead of leaving the second to write through
                tables belonging to the first.
        """
        try:
            mapper = class_mapper(model)
        except UnmappedClassError:
            return False
        if mapper.local_table is table:
            return True

        raise InvalidConfigurationError(
            f"{model.__name__} is already mapped onto {mapped_table(model).fullname!r}, so it "
            f"cannot also be mapped onto {table.fullname!r}; one deployment of this package per "
            "process.",
        )
