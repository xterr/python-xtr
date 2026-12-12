"""Registering where a deployment keeps its passkeys and their users.

One of four answers: in a database, in this process, in stores the application
answers for, or — until a deployment says — in stores that refuse and name the
setting the first time one is asked for. The database answer needs the ORM,
which the package's ``orm`` extra installs and the orm bundle serves: nothing
here imports it unless that bundle is active, and without it the build is
refused naming both.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Final, final

from xtr_dependency_injection import bundle_active, named_factory
from xtr_event_dispatcher_contracts import EventDispatcherInterface

from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError
from xtr_security_webauthn.repository import in_memory
from xtr_security_webauthn.repository.credential_record_repository_interface import (
    CredentialRecordRepositoryInterface,
)
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
    PublicKeyCredentialUserEntityRepositoryInterface,
)
from xtr_security_webauthn.service.credentials_revoker import CredentialsRevoker
from xtr_security_webauthn.service.credentials_revoker_interface import (
    CredentialsRevokerInterface,
)

from ._no_persistence import (
    refuse_an_unnamed_store,
    refusing_store_factory,
    unconfigured_store_factories,
)
from .persistence_configs import (
    CustomPersistenceConfig,
    InMemoryPersistenceConfig,
    OrmPersistenceConfig,
)

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator
    from xtr_orm.bundle import OrmMappingsPass

    from .webauthn_config import WebauthnConfig

__all__ = ["PERSISTENCE_ORM_CONNECTION", "PERSISTENCE_ORM_ENABLED", "PersistenceWiring"]

PERSISTENCE_ORM_ENABLED: Final = "webauthn.persistence.orm.enabled"
"""Whether this deployment keeps its passkeys in a database."""

PERSISTENCE_ORM_CONNECTION: Final = "webauthn.persistence.orm.connection"
"""Which connection's tables they live in."""

_NO_ORM_BUNDLE: Final = (
    "This deployment keeps its passkeys in a database (persistence=OrmPersistenceConfig()), "
    "but the orm bundle is not active, so there is no connection to keep them through. Install "
    'the package\'s orm extra — uv add "xtr-security-webauthn[orm]" — and list OrmBundle in the '
    "application's bundles, or choose another persistence."
)


@final
class PersistenceWiring:
    """Registers the stores of one deployment, and refuses ones nothing can serve.

    It outlives ``load_extension``: the mappings pass is built in ``build``
    and handed its driver once the stores are registered, and a store an
    application named is looked for once every bundle has loaded.
    """

    __slots__ = ("_custom", "_mappings", "_orm")

    def __init__(self) -> None:
        """Hold nothing yet: the pass arrives in ``build``, the stores in ``load_extension``."""
        self._mappings: OrmMappingsPass | None = None
        self._custom: CustomPersistenceConfig | None = None
        self._orm: OrmPersistenceConfig | None = None

    def mappings_pass(self, builder: ContainerBuilder) -> OrmMappingsPass | None:
        """Return the pass loading this package's tables, when the orm bundle is active."""
        self._mappings = None
        if not bundle_active(builder, "orm"):
            return None
        from xtr_orm.bundle import (  # noqa: PLC0415 -- the orm extra is optional, imported only with its bundle active
            OrmMappingsPass,
        )

        self._mappings = OrmMappingsPass(PERSISTENCE_ORM_CONNECTION, PERSISTENCE_ORM_ENABLED)
        return self._mappings

    def register(
        self, config: WebauthnConfig, services: ServiceConfigurator, builder: ContainerBuilder
    ) -> None:
        """Register where this deployment's passkeys live, and the revoker over them."""
        persistence = config.persistence
        self._custom = persistence if isinstance(persistence, CustomPersistenceConfig) else None
        self._orm = persistence if isinstance(persistence, OrmPersistenceConfig) else None
        if isinstance(persistence, OrmPersistenceConfig):
            self._register_orm(config, persistence, services, builder)
        elif isinstance(persistence, InMemoryPersistenceConfig):
            _ = services.set(in_memory.CredentialRecordRepository)
            services.alias(
                CredentialRecordRepositoryInterface, in_memory.CredentialRecordRepository
            )
            _ = services.set(in_memory.PublicKeyCredentialUserEntityRepository)
            services.alias(
                PublicKeyCredentialUserEntityRepositoryInterface,
                in_memory.PublicKeyCredentialUserEntityRepository,
            )
            _register_revoker(services)
        elif isinstance(persistence, CustomPersistenceConfig):
            _register_custom(persistence, services)
        else:
            for factory in unconfigured_store_factories():
                _ = services.set(factory)

    def refuse_what_nothing_can_serve(self, builder: ContainerBuilder) -> None:
        """Refuse a persistence this container cannot answer for.

        Raises:
            InvalidConfigurationError: When the passkeys are kept in a database
                and the orm bundle is not active, or a store the application
                named is not a registered service.
        """
        if self._orm is not None and not bundle_active(builder, "orm"):
            raise InvalidConfigurationError(_NO_ORM_BUNDLE)
        if self._custom is None:
            return
        for setting, store in _named_stores(self._custom):
            if store is not None and not builder.has(store):
                raise InvalidConfigurationError(
                    f'The setting "{setting}" names {store.__qualname__}, which is not a '
                    "registered service; register it, or name one that is."
                )

    def _register_orm(
        self,
        config: WebauthnConfig,
        persistence: OrmPersistenceConfig,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
    ) -> None:
        """Keep everything in the named connection's tables; nothing without the orm bundle."""
        if not bundle_active(builder, "orm"):
            return
        from xtr_security_webauthn.persistence.mapping.driver import (  # noqa: PLC0415 -- imported only where passkeys are kept in a database
            Driver,
        )
        from xtr_security_webauthn.repository import (  # noqa: PLC0415 -- imported only where passkeys are kept in a database
            orm,
        )

        from ._persistence_factories import (  # noqa: PLC0415 -- imported only where passkeys are kept in a database
            credential_record_repository_factory,
            user_entity_repository_factory,
        )

        connection = persistence.connection
        wanted = True
        builder.set_parameter(PERSISTENCE_ORM_ENABLED, wanted)
        builder.set_parameter(PERSISTENCE_ORM_CONNECTION, connection)
        record_class = config.credential_record.classname
        entity_class = config.user_entity.classname
        _ = services.set(credential_record_repository_factory(connection, record_class))
        services.alias(CredentialRecordRepositoryInterface, orm.CredentialRecordRepository)
        _ = services.set(user_entity_repository_factory(connection, entity_class))
        services.alias(
            PublicKeyCredentialUserEntityRepositoryInterface,
            orm.PublicKeyCredentialUserEntityRepository,
        )
        _register_revoker(services)
        if self._mappings is not None:
            self._mappings.set_driver(
                Driver(
                    persistence.table_prefix,
                    credential_record_class=record_class,
                    user_entity_class=entity_class,
                )
            )


def _named_stores(persistence: CustomPersistenceConfig) -> tuple[tuple[str, type | None], ...]:
    """Return each setting of a custom persistence with the store it names."""
    return (
        ("persistence.credential_record_repository", persistence.credential_record_repository),
        ("persistence.user_entity_repository", persistence.user_entity_repository),
        ("persistence.credentials_revoker", persistence.credentials_revoker),
    )


def _register_custom(persistence: CustomPersistenceConfig, services: ServiceConfigurator) -> None:
    """Point every interface at the store named; have the others refuse, naming their setting."""
    repositories: tuple[type, ...] = (
        CredentialRecordRepositoryInterface,
        PublicKeyCredentialUserEntityRepositoryInterface,
    )
    named = _named_stores(persistence)[: len(repositories)]
    for (setting, store), interface in zip(named, repositories, strict=True):
        if store is not None:
            services.alias(interface, store)
        else:
            _ = services.set(
                refusing_store_factory(interface, partial(refuse_an_unnamed_store, setting))
            )
    if persistence.credentials_revoker is not None:
        services.alias(CredentialsRevokerInterface, persistence.credentials_revoker)
    else:
        _register_revoker(services)


def _register_revoker(services: ServiceConfigurator) -> None:
    """Register the bundle's own revoker, over the two stores."""

    def webauthn_credentials_revoker(
        credential_record_repository: CredentialRecordRepositoryInterface,
        user_entity_repository: PublicKeyCredentialUserEntityRepositoryInterface,
        event_dispatcher: EventDispatcherInterface,
    ) -> CredentialsRevoker:
        return CredentialsRevoker(
            credential_record_repository, user_entity_repository, event_dispatcher
        )

    webauthn_credentials_revoker.__annotations__ = {
        "credential_record_repository": CredentialRecordRepositoryInterface,
        "user_entity_repository": PublicKeyCredentialUserEntityRepositoryInterface,
        "event_dispatcher": EventDispatcherInterface,
        "return": CredentialsRevoker,
    }
    _ = services.set(named_factory(webauthn_credentials_revoker, "webauthn_credentials_revoker"))
    services.alias(CredentialsRevokerInterface, CredentialsRevoker)
