"""What stands in for the stores a deployment has not named.

The bundle has to build without configuration, and a passkey with nowhere to be
kept cannot work — so every store is registered as something that refuses,
naming the setting, the first time one is asked for. Registering nothing
instead would leave the container reporting an unknown service, which says
nothing about the setting that is missing. A store an application's own
persistence leaves unnamed refuses the same way, naming its own setting.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, NoReturn

from xtr_dependency_injection import named_factory

from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError
from xtr_security_webauthn.repository.credential_record_repository_interface import (
    CredentialRecordRepositoryInterface,
)
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
    PublicKeyCredentialUserEntityRepositoryInterface,
)
from xtr_security_webauthn.service.credentials_revoker_interface import (
    CredentialsRevokerInterface,
)

if TYPE_CHECKING:
    from collections.abc import Callable

__all__ = [
    "CONFIG_FILE",
    "UNCONFIGURED_STORES",
    "refuse_an_unnamed_store",
    "refuse_without_persistence",
    "refusing_store_factory",
    "unconfigured_store_factories",
]

CONFIG_FILE: Final = "<app>/config/packages/webauthn.py"
"""Where an application writes this bundle's configuration."""

UNCONFIGURED_STORES: Final[tuple[type, ...]] = (
    CredentialRecordRepositoryInterface,
    PublicKeyCredentialUserEntityRepositoryInterface,
    CredentialsRevokerInterface,
)
"""Every store a persistence supplies, each of which has to answer for itself."""


def unconfigured_store_factories() -> tuple[Callable[..., object], ...]:
    """Return one refusing factory per store, keyed by the interface it fills."""
    return tuple(
        refusing_store_factory(interface, refuse_without_persistence)
        for interface in UNCONFIGURED_STORES
    )


def refusing_store_factory(
    interface: type,
    refusal: Callable[[], NoReturn],
) -> Callable[..., object]:
    """Return a factory of ``interface`` that refuses through ``refusal`` when asked for."""

    def webauthn_unconfigured_store() -> object:
        refusal()

    webauthn_unconfigured_store.__annotations__ = {"return": interface}

    return named_factory(
        webauthn_unconfigured_store,
        f"webauthn_unconfigured_{interface.__name__}",
    )


def refuse_without_persistence() -> NoReturn:
    """Refuse passkeys with nowhere to be kept.

    Raises:
        InvalidConfigurationError: Always. Registered in place of every store
            when ``persistence`` is unset, so the refusal arrives when one is
            first asked for rather than when the container is built.
    """
    raise InvalidConfigurationError(
        'The setting "persistence" is not configured, so there is nowhere for the passkeys '
        f"to be kept. Write it in {CONFIG_FILE}: "
        "persistence=InMemoryPersistenceConfig() for a test or a demonstration, "
        "OrmPersistenceConfig() for a database, CustomPersistenceConfig(...) for stores the "
        "application already has.",
    )


def refuse_an_unnamed_store(setting: str) -> NoReturn:
    """Refuse a store the application's own persistence left unnamed.

    Raises:
        InvalidConfigurationError: Always, naming the setting that would name it.
    """
    raise InvalidConfigurationError(
        f'The setting "{setting}" is not configured: this deployment keeps its passkeys in '
        "stores of its own and named none for this one. Name the store in "
        f"CustomPersistenceConfig in {CONFIG_FILE}, registered as a service.",
    )
