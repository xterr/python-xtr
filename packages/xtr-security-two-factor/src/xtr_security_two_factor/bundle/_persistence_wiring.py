"""Registering where a deployment keeps its users' second factors.

One of four answers: in a database, in this process, in stores the application
answers for, or — until a deployment says — in stores that refuse and name the
setting. Kept apart from the bundle because it is the one choice that decides a
whole set of services, and because two of the four have something to say once
every bundle has loaded.

The database answer needs the ORM, which the package's ``orm`` extra installs
and the orm bundle serves. Nothing here imports it unless that bundle is
active: the mappings pass is built only then, and the stored repositories are
registered only then — without it, the build is refused naming both.

The factors are features of their own — an authenticator app, backup codes,
trusted browsers, codes by email — each switched on by its own setting
(:class:`KeptFactors`), and a factor switched off has no repository, no table,
and no part in the revoker.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final

from xtr_clock import ClockInterface
from xtr_dependency_injection import bundle_active

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_two_factor.repository.backup_code_repository_interface import (
    BackupCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.email_auth_code_repository_interface import (
    EmailAuthCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.email_credential_repository_interface import (
    EmailCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.in_memory.backup_code_repository import (
    BackupCodeRepository as InMemoryBackupCodeRepository,
)
from xtr_security_two_factor.repository.in_memory.email_auth_code_repository import (
    EmailAuthCodeRepository as InMemoryEmailAuthCodeRepository,
)
from xtr_security_two_factor.repository.in_memory.email_credential_repository import (
    EmailCredentialRepository as InMemoryEmailCredentialRepository,
)
from xtr_security_two_factor.repository.in_memory.totp_credential_repository import (
    TotpCredentialRepository as InMemoryTotpCredentialRepository,
)
from xtr_security_two_factor.repository.in_memory.trusted_device_repository import (
    TrustedDeviceRepository as InMemoryTrustedDeviceRepository,
)
from xtr_security_two_factor.repository.totp_credential_repository_interface import (
    TotpCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.trusted_device_repository_interface import (
    TrustedDeviceRepositoryInterface,
)
from xtr_security_two_factor.service.credentials_revoker import CredentialsRevoker
from xtr_security_two_factor.service.credentials_revoker_interface import (
    CredentialsRevokerInterface,
)

from ._application_stores import (
    refuse_unnamed_stores,
    refuse_unregistered_stores,
    register_custom,
)
from ._kept_factors import KeptFactors
from ._no_persistence import unconfigured_store_factories
from .persistence_configs import (
    CustomPersistenceConfig,
    InMemoryPersistenceConfig,
    OrmPersistenceConfig,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator
    from xtr_orm.bundle import OrmMappingsPass

    from .two_factor_config import TwoFactorConfig

__all__ = [
    "PERSISTENCE_ORM_CONNECTION",
    "PERSISTENCE_ORM_ENABLED",
    "PersistenceWiring",
    "credentials_revoker_factory",
]

PERSISTENCE_ORM_ENABLED: Final = "two_factor.persistence.orm.enabled"
"""Whether this deployment keeps its users' second factors in a database."""

PERSISTENCE_ORM_CONNECTION: Final = "two_factor.persistence.orm.connection"
"""Which connection's tables they live in."""

_NO_ORM_BUNDLE: Final = (
    "This deployment keeps its users' second factors in a database "
    "(persistence=OrmPersistenceConfig()), but the orm bundle is not active, so there is no "
    "connection to keep them through. Install the package's orm extra — "
    'uv add "xtr-security-two-factor[orm]" — and list OrmBundle in the application\'s bundles, '
    "or choose another persistence."
)
"""What a deployment keeping its factors in a database but listing no orm bundle is told."""


@final
class PersistenceWiring:
    """Registers the stores of one deployment, and refuses ones nothing can serve.

    It outlives the ``load_extension`` hook because two of its answers are only
    final later: the mappings pass is handed its driver while the services are
    registered, and a store an application named is looked for once every
    bundle has loaded and every scan has been read.
    """

    __slots__ = ("_custom", "_kept", "_mappings", "_orm")

    def __init__(self) -> None:
        """Hold nothing yet: the pass arrives in ``build``, the stores in ``load_extension``."""
        self._mappings: OrmMappingsPass | None = None
        self._custom: CustomPersistenceConfig | None = None
        self._orm: OrmPersistenceConfig | None = None
        self._kept = KeptFactors()

    def mappings_pass(self, builder: ContainerBuilder) -> OrmMappingsPass | None:
        """Return the pass loading this package's tables, when the orm bundle is active.

        Built while the container is being wired — before the persistence a
        deployment chose has been read — and remembered, so the driver can be
        handed over once there is one. Without the orm bundle there is nothing
        to load the tables into, and the ORM is not even imported.
        """
        self._mappings = None
        if not bundle_active(builder, "orm"):
            return None
        from xtr_orm.bundle import (  # noqa: PLC0415 -- the orm extra is optional, imported only with its bundle active
            OrmMappingsPass,
        )

        self._mappings = OrmMappingsPass(PERSISTENCE_ORM_CONNECTION, PERSISTENCE_ORM_ENABLED)

        return self._mappings

    def register(
        self,
        config: TwoFactorConfig,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
    ) -> None:
        """Register where this deployment's second factors live."""
        persistence = config.persistence
        kept = KeptFactors.of(config)
        self._kept = kept
        self._custom = None
        self._orm = None
        if isinstance(persistence, OrmPersistenceConfig):
            self._orm = persistence
            self._register_orm(config, persistence, services, builder, kept)
        elif isinstance(persistence, InMemoryPersistenceConfig):
            _register_in_memory(services, kept)
        elif isinstance(persistence, CustomPersistenceConfig):
            self._custom = persistence
            _register_custom(persistence, services, kept)
        else:
            # Nothing was chosen. Every store refuses when it is first asked
            # for, naming the setting — rather than the container reporting an
            # unknown service, which says nothing about what is missing.
            for factory in unconfigured_store_factories(kept):
                _ = services.set(factory)

    def refuse_what_nothing_can_serve(self, builder: ContainerBuilder) -> None:
        """Refuse a persistence this container cannot answer for.

        Raises:
            InvalidConfigurationError: When this deployment keeps its factors
                in a database and the orm bundle is not active, so nothing
                would build the connection they live on; or when it named
                stores of its own and one of them is not a registered service,
                or a factor it switches on has none.
        """
        if self._custom is not None:
            refuse_unregistered_stores(self._custom, builder, self._kept)
            refuse_unnamed_stores(self._custom, self._kept)
        if self._orm is not None and not bundle_active(builder, "orm"):
            raise InvalidConfigurationError(_NO_ORM_BUNDLE)

    def _register_orm(
        self,
        config: TwoFactorConfig,
        persistence: OrmPersistenceConfig,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
        kept: KeptFactors,
    ) -> None:
        """Keep everything in the named connection's tables.

        Registers nothing without the orm bundle: the refusal follows in
        ``process``, and importing the stored repositories would fail first
        where the extra is not installed. A factor switched off has neither a
        repository nor a table.
        """
        if not bundle_active(builder, "orm"):
            return
        from xtr_security_two_factor.persistence.mapping.driver import (  # noqa: PLC0415 -- imported only where the factors are kept in a database
            Driver,
        )
        from xtr_security_two_factor.repository.orm import (  # noqa: PLC0415 -- imported only where the factors are kept in a database
            BackupCodeRepository,
            EmailAuthCodeRepository,
            EmailCredentialRepository,
            TotpCredentialRepository,
            TrustedDeviceRepository,
        )

        from ._persistence_factories import (  # noqa: PLC0415 -- imported only where the factors are kept in a database
            backup_code_repository_factory,
            email_auth_code_repository_factory,
            email_credential_repository_factory,
            totp_credential_repository_factory,
            trusted_device_repository_factory,
        )

        connection = persistence.connection
        # The flag the mappings pass reads: it being set at all is what says the
        # tables are wanted.
        wanted = True
        builder.set_parameter(PERSISTENCE_ORM_ENABLED, wanted)
        builder.set_parameter(PERSISTENCE_ORM_CONNECTION, connection)
        totp_credential_class = config.totp_credential.classname if kept.totp_credentials else None
        backup_code_class = config.backup_code.classname if kept.backup_codes else None
        trusted_device_class = config.trusted_device.classname if kept.trusted_devices else None
        email_credential_class = config.email_credential.classname if kept.email else None
        email_auth_code_class = config.email_auth_code.classname if kept.email else None
        if totp_credential_class is not None:
            _ = services.set(totp_credential_repository_factory(connection, totp_credential_class))
            services.alias(TotpCredentialRepositoryInterface, TotpCredentialRepository)
        if backup_code_class is not None:
            _ = services.set(backup_code_repository_factory(connection, backup_code_class))
            services.alias(BackupCodeRepositoryInterface, BackupCodeRepository)
        if trusted_device_class is not None:
            _ = services.set(trusted_device_repository_factory(connection, trusted_device_class))
            services.alias(TrustedDeviceRepositoryInterface, TrustedDeviceRepository)
        if email_credential_class is not None and email_auth_code_class is not None:
            _ = services.set(
                email_credential_repository_factory(connection, email_credential_class),
            )
            services.alias(EmailCredentialRepositoryInterface, EmailCredentialRepository)
            _ = services.set(email_auth_code_repository_factory(connection, email_auth_code_class))
            services.alias(EmailAuthCodeRepositoryInterface, EmailAuthCodeRepository)
        _register_revoker(
            services,
            totp_credentials=kept.totp_credentials,
            backup_codes=kept.backup_codes,
            trusted_devices=kept.trusted_devices,
            email=kept.email,
        )
        if self._mappings is not None:
            # The tables join the connection's definitions while the container
            # is compiled, which is early enough for a revision to be diffed
            # from them.
            self._mappings.set_driver(
                Driver(
                    persistence.table_prefix,
                    totp_credential_class=totp_credential_class,
                    backup_code_class=backup_code_class,
                    trusted_device_class=trusted_device_class,
                    email_credential_class=email_credential_class,
                    email_auth_code_class=email_auth_code_class,
                ),
            )


def credentials_revoker_factory(
    *,
    totp_credentials: bool,
    backup_codes: bool,
    trusted_devices: bool,
    email: bool,
) -> Callable[..., CredentialsRevoker]:
    """Return the factory of the revoker over the repositories a deployment keeps.

    A repository the deployment does not keep is never asked for: its
    parameter is left unnamed, and the container leaves it at its default.
    """

    def two_factor_credentials_revoker(
        totp_credential_repository: TotpCredentialRepositoryInterface | None = None,
        backup_code_repository: BackupCodeRepositoryInterface | None = None,
        trusted_device_repository: TrustedDeviceRepositoryInterface | None = None,
        email_credential_repository: EmailCredentialRepositoryInterface | None = None,
        email_auth_code_repository: EmailAuthCodeRepositoryInterface | None = None,
    ) -> CredentialsRevoker:
        return CredentialsRevoker(
            totp_credential_repository=totp_credential_repository,
            backup_code_repository=backup_code_repository,
            trusted_device_repository=trusted_device_repository,
            email_credential_repository=email_credential_repository,
            email_auth_code_repository=email_auth_code_repository,
        )

    annotations: dict[str, object] = {"return": CredentialsRevoker}
    # Named only when kept, and never as an optional: the container leaves a
    # parameter annotated ``T | None`` to its default.
    if totp_credentials:
        annotations["totp_credential_repository"] = TotpCredentialRepositoryInterface
    if backup_codes:
        annotations["backup_code_repository"] = BackupCodeRepositoryInterface
    if trusted_devices:
        annotations["trusted_device_repository"] = TrustedDeviceRepositoryInterface
    if email:
        annotations["email_credential_repository"] = EmailCredentialRepositoryInterface
        annotations["email_auth_code_repository"] = EmailAuthCodeRepositoryInterface
    two_factor_credentials_revoker.__annotations__ = annotations

    return two_factor_credentials_revoker


def _register_in_memory(services: ServiceConfigurator, kept: KeptFactors) -> None:
    """Keep every factor the deployment keeps in this process, forgotten when it ends."""
    if kept.totp_credentials:
        _ = services.set(InMemoryTotpCredentialRepository)
        services.alias(TotpCredentialRepositoryInterface, InMemoryTotpCredentialRepository)
    if kept.backup_codes:
        _ = services.set(InMemoryBackupCodeRepository)
        services.alias(BackupCodeRepositoryInterface, InMemoryBackupCodeRepository)
    if kept.trusted_devices:
        _ = services.set(_in_memory_trusted_device_repository)
        services.alias(TrustedDeviceRepositoryInterface, InMemoryTrustedDeviceRepository)
    if kept.email:
        _ = services.set(InMemoryEmailCredentialRepository)
        services.alias(EmailCredentialRepositoryInterface, InMemoryEmailCredentialRepository)
        _ = services.set(InMemoryEmailAuthCodeRepository)
        services.alias(EmailAuthCodeRepositoryInterface, InMemoryEmailAuthCodeRepository)
    _register_revoker(
        services,
        totp_credentials=kept.totp_credentials,
        backup_codes=kept.backup_codes,
        trusted_devices=kept.trusted_devices,
        email=kept.email,
    )


def _register_custom(
    persistence: CustomPersistenceConfig,
    services: ServiceConfigurator,
    kept: KeptFactors,
) -> None:
    """Keep the factors the deployment keeps in the application's stores; revoke through them."""
    register_custom(persistence, services, kept)
    if persistence.credentials_revoker is not None:
        return
    _register_revoker(
        services,
        totp_credentials=kept.totp_credentials
        and persistence.totp_credential_repository is not None,
        backup_codes=kept.backup_codes and persistence.backup_code_repository is not None,
        trusted_devices=kept.trusted_devices and persistence.trusted_device_repository is not None,
        email=kept.email
        and persistence.email_credential_repository is not None
        and persistence.email_auth_code_repository is not None,
    )


def _register_revoker(
    services: ServiceConfigurator,
    *,
    totp_credentials: bool,
    backup_codes: bool,
    trusted_devices: bool,
    email: bool,
) -> None:
    """Register the bundle's own revoker over the repositories the deployment keeps."""
    _ = services.set(
        credentials_revoker_factory(
            totp_credentials=totp_credentials,
            backup_codes=backup_codes,
            trusted_devices=trusted_devices,
            email=email,
        ),
    )
    services.alias(CredentialsRevokerInterface, CredentialsRevoker)


def _in_memory_trusted_device_repository(clock: ClockInterface) -> InMemoryTrustedDeviceRepository:
    """Build the trusted browsers' in-process repository, on the application's clock."""
    return InMemoryTrustedDeviceRepository(clock)


_in_memory_trusted_device_repository.__annotations__ = {
    "clock": ClockInterface,
    "return": InMemoryTrustedDeviceRepository,
}
