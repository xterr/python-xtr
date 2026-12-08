"""The places a deployment can keep its users' second factors.

One of these, and only one, is named as the bundle's ``persistence``, told
apart by its ``type`` field. They share a file because they are the variants
of one choice — the configuration a ``persistence`` field picks between —
rather than unrelated settings.
"""

from __future__ import annotations

# The kernel reads a bundle configuration's annotations at runtime, and every
# store type here is a service the bundle points an interface at.
import builtins
from dataclasses import dataclass
from typing import Literal

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_two_factor.repository.backup_code_repository_interface import (  # noqa: TC001 -- a bundle config: its annotations are read at runtime
    BackupCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.email_auth_code_repository_interface import (  # noqa: TC001 -- a bundle config: its annotations are read at runtime
    EmailAuthCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.email_credential_repository_interface import (  # noqa: TC001 -- a bundle config: its annotations are read at runtime
    EmailCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.totp_credential_repository_interface import (  # noqa: TC001 -- a bundle config: its annotations are read at runtime
    TotpCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.trusted_device_repository_interface import (  # noqa: TC001 -- a bundle config: its annotations are read at runtime
    TrustedDeviceRepositoryInterface,
)
from xtr_security_two_factor.service.credentials_revoker_interface import (  # noqa: TC001 -- a bundle config: its annotations are read at runtime
    CredentialsRevokerInterface,
)

__all__ = ["CustomPersistenceConfig", "InMemoryPersistenceConfig", "OrmPersistenceConfig"]


@dataclass(frozen=True, slots=True)
class OrmPersistenceConfig:
    """The users' second factors in a database, through the ORM integration.

    Needs the package's ``orm`` extra and the orm bundle active: the build is
    refused, naming both, without them. The package ships the mapping, not the
    revisions: the tables join the definitions of the named connection while
    the container is compiled, and the application writes its own revision
    with ``orm:migrations:diff``.

    Attributes:
        connection: The name of the connection the tables belong to and the
            repositories read and write through.
        table_prefix: What every table of this package is named under, so its
            tables cannot collide with an application's own.
        type: The discriminator, always ``"orm"``.

    Raises:
        InvalidConfigurationError: When ``connection`` is empty.
    """

    connection: str = "default"
    table_prefix: str = "two_factor_"
    type: Literal["orm"] = "orm"

    def __post_init__(self) -> None:
        """Refuse a connection that names nothing."""
        if self.connection == "":
            raise InvalidConfigurationError(
                'The setting "persistence.connection" must name the connection the tables '
                "belong to; it is empty.",
            )


@dataclass(frozen=True, slots=True)
class InMemoryPersistenceConfig:
    """The users' second factors in this process, forgotten when it ends.

    For tests, and for a demonstration a deployment runs once. Nothing is
    written down, so every user enrols again at each start — and a time step
    claimed, a code spent or a validator changed is decided once only within
    one process, which is why a deployment serving more than one does not use
    this.

    Attributes:
        type: The discriminator, always ``"in_memory"``.
    """

    type: Literal["in_memory"] = "in_memory"


@dataclass(frozen=True, slots=True)
class CustomPersistenceConfig:
    """The users' second factors wherever the application already keeps them.

    The bundle registers no store of its own: it points each repository
    interface at the service named here, so an application keeping the
    authenticator app's secret on its own user table answers for it, and the
    rest of the second step is unchanged. Each store named must be a service
    the application registers — the build is refused naming any that is not.

    Every store is optional, because the factors are independent of one
    another: a deployment answers for the ones it keeps. A store left unnamed
    refuses when it is first asked for, naming its setting.

    Attributes:
        totp_credential_repository: Where the authenticator-app enrolments are
            kept.
        backup_code_repository: Where the backup codes are kept.
        trusted_device_repository: Where the trusted browsers are kept.
        email_credential_repository: Where the email addresses codes are sent
            to are kept.
        email_auth_code_repository: Where the codes sent by email are kept.
        credentials_revoker: What forgets every second factor of a user at
            once — when left unnamed, the bundle's own, through the stores
            named beside it.
        type: The discriminator, always ``"custom"``.

    Raises:
        InvalidConfigurationError: When a store is named by something that is
            not a class.
    """

    totp_credential_repository: builtins.type[TotpCredentialRepositoryInterface] | None = None
    backup_code_repository: builtins.type[BackupCodeRepositoryInterface] | None = None
    trusted_device_repository: builtins.type[TrustedDeviceRepositoryInterface] | None = None
    email_credential_repository: builtins.type[EmailCredentialRepositoryInterface] | None = None
    email_auth_code_repository: builtins.type[EmailAuthCodeRepositoryInterface] | None = None
    credentials_revoker: builtins.type[CredentialsRevokerInterface] | None = None
    type: Literal["custom"] = "custom"

    def __post_init__(self) -> None:
        """Refuse a store named by something the container could not build."""
        for setting, named in (
            ("totp_credential_repository", self.totp_credential_repository),
            ("backup_code_repository", self.backup_code_repository),
            ("trusted_device_repository", self.trusted_device_repository),
            ("email_credential_repository", self.email_credential_repository),
            ("email_auth_code_repository", self.email_auth_code_repository),
            ("credentials_revoker", self.credentials_revoker),
        ):
            # The annotations are not checked where the configuration is
            # written, so a store is weighed for what it holds.
            if named is not None and not isinstance(named, builtins.type):  # pyright: ignore[reportUnnecessaryIsInstance] -- see above
                raise InvalidConfigurationError(
                    f'The setting "persistence.{setting}" must name a class of the '
                    f"application's own, registered as a service; it names {named!r}.",
                )
