"""Building the repositories that keep passkeys and their users in a database.

A factory rather than a plain registration, because each reads and writes
through the connection the deployment named, into the class it configured.
Each repository is handed the kernel's scope factory and the connection
registry rather than a session: every read and write runs in a unit of work of
its own, so counting a sign-in commits nothing the application has pending.

Imported only where a deployment keeps its passkeys in a database with the orm
bundle active: everything here needs the ORM.
"""

from __future__ import annotations

from collections.abc import (
    Callable,  # noqa: TC003 -- the container evaluates these annotations at runtime
)
from typing import TYPE_CHECKING

from xtr_dependency_injection import ScopeFactoryInterface, named_factory
from xtr_orm import (
    ConnectionRegistry,
)

from xtr_security_webauthn.repository.orm.credential_record_repository import (
    CredentialRecordRepository,
)
from xtr_security_webauthn.repository.orm.public_key_credential_user_entity_repository import (
    PublicKeyCredentialUserEntityRepository,
)

if TYPE_CHECKING:
    from xtr_security_webauthn.model.abstract_credential_record import AbstractCredentialRecord
    from xtr_security_webauthn.model.abstract_user_entity import AbstractUserEntity

__all__ = ["credential_record_repository_factory", "user_entity_repository_factory"]


def credential_record_repository_factory(
    connection: str, record_class: type[AbstractCredentialRecord]
) -> Callable[..., CredentialRecordRepository]:
    """Return a factory building the passkeys' repository on ``connection``."""

    def webauthn_orm_credential_record_repository(
        scope_factory: ScopeFactoryInterface, connection_registry: ConnectionRegistry
    ) -> CredentialRecordRepository:
        return CredentialRecordRepository(
            scope_factory, connection_registry, connection, record_class
        )

    webauthn_orm_credential_record_repository.__annotations__ = {
        "scope_factory": ScopeFactoryInterface,
        "connection_registry": ConnectionRegistry,
        "return": CredentialRecordRepository,
    }
    return named_factory(
        webauthn_orm_credential_record_repository, "webauthn_orm_credential_record_repository"
    )


def user_entity_repository_factory(
    connection: str, entity_class: type[AbstractUserEntity]
) -> Callable[..., PublicKeyCredentialUserEntityRepository]:
    """Return a factory building the users' repository on ``connection``."""

    def webauthn_orm_user_entity_repository(
        scope_factory: ScopeFactoryInterface, connection_registry: ConnectionRegistry
    ) -> PublicKeyCredentialUserEntityRepository:
        return PublicKeyCredentialUserEntityRepository(
            scope_factory, connection_registry, connection, entity_class
        )

    webauthn_orm_user_entity_repository.__annotations__ = {
        "scope_factory": ScopeFactoryInterface,
        "connection_registry": ConnectionRegistry,
        "return": PublicKeyCredentialUserEntityRepository,
    }
    return named_factory(webauthn_orm_user_entity_repository, "webauthn_orm_user_entity_repository")
