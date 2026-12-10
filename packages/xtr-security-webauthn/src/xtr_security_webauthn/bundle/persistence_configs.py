"""The places a deployment can keep its passkeys.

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

from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError
from xtr_security_webauthn.repository.credential_record_repository_interface import (  # noqa: TC001 -- a bundle config: its annotations are read at runtime
    CredentialRecordRepositoryInterface,
)
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501, TC001 -- a module path cannot wrap; a bundle config: its annotations are read at runtime
    PublicKeyCredentialUserEntityRepositoryInterface,
)
from xtr_security_webauthn.service.credentials_revoker_interface import (  # noqa: TC001 -- a bundle config: its annotations are read at runtime
    CredentialsRevokerInterface,
)

__all__ = ["CustomPersistenceConfig", "InMemoryPersistenceConfig", "OrmPersistenceConfig"]


@dataclass(frozen=True, slots=True)
class OrmPersistenceConfig:
    """The passkeys in a database, through the ORM integration.

    Needs the package's ``orm`` extra and the orm bundle active. The package
    ships the mapping, not the revisions: the tables join the definitions of
    the named connection while the container is compiled, and the application
    writes its own revision with ``orm:migrations:diff``.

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
    table_prefix: str = "webauthn_"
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
    """The passkeys in this process, forgotten when it ends.

    For tests, and for a demonstration a deployment runs once. Nothing is
    written down, so every user registers again at each start — and a sign-in
    counted or a credential id refused is decided within one process only,
    which is why a deployment serving more than one does not use this.

    Attributes:
        type: The discriminator, always ``"in_memory"``.
    """

    type: Literal["in_memory"] = "in_memory"


@dataclass(frozen=True, slots=True)
class CustomPersistenceConfig:
    """The passkeys wherever the application already keeps them.

    The bundle registers no store of its own: it points each repository
    interface at the service named here. Each store named must be a service
    the application registers. Every store is optional: one left unnamed
    refuses when it is first asked for, naming its setting — and an unnamed
    revoker is the bundle's own, over the two stores.

    Attributes:
        credential_record_repository: Where the passkeys are kept.
        user_entity_repository: Where the users they sign in are kept.
        credentials_revoker: What forgets every passkey of a user at once.
        type: The discriminator, always ``"custom"``.

    Raises:
        InvalidConfigurationError: When a store is named by something that is
            not a class.
    """

    credential_record_repository: builtins.type[CredentialRecordRepositoryInterface] | None = None
    user_entity_repository: (
        builtins.type[PublicKeyCredentialUserEntityRepositoryInterface] | None
    ) = None
    credentials_revoker: builtins.type[CredentialsRevokerInterface] | None = None
    type: Literal["custom"] = "custom"

    def __post_init__(self) -> None:
        """Refuse a store named by something the container could not build."""
        for setting, named in (
            ("credential_record_repository", self.credential_record_repository),
            ("user_entity_repository", self.user_entity_repository),
            ("credentials_revoker", self.credentials_revoker),
        ):
            # The annotations are not checked where the configuration is
            # written, so a store is weighed for what it holds.
            if named is not None and not isinstance(named, builtins.type):  # pyright: ignore[reportUnnecessaryIsInstance] -- see above
                raise InvalidConfigurationError(
                    f'The setting "persistence.{setting}" must name a class of the '
                    f"application's own, registered as a service; it names {named!r}.",
                )
