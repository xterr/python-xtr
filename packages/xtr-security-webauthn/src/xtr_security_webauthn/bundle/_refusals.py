"""The refusals a firewall's passkey sign-in is checked against once the container is complete.

Each names the firewall and the setting, and says what to change: a
configuration the sign-in cannot keep its promise under would otherwise build,
and fail at the first passkey.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from xtr_dependency_injection import bundle_active
from xtr_rate_limiter.storage.storage_interface import StorageInterface
from xtr_security.bundle import SecurityConfig

from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError

from .options_storage_configs import CacheOptionsStorageConfig
from .webauthn_authenticator_config import WebauthnAuthenticatorConfig
from .webauthn_config import WebauthnConfig

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder

__all__ = ["refuse_unservable_firewalls"]

_NO_CACHE_BUNDLE: Final = (
    'The setting "options_storage" keeps pending options in a cache pool '
    "(CacheOptionsStorageConfig()), but the cache bundle is not active. Install xtr-cache and "
    "list CacheBundle in the application's bundles, or keep them in the session."
)


def refuse_unservable_firewalls(builder: ContainerBuilder) -> None:
    """Refuse a storage of pending options, or a count of them, nothing can serve.

    Read once the application's services are registered, so a storage the
    application registers itself counts.

    Raises:
        InvalidConfigurationError: When pending options are kept in a cache
            pool and the cache bundle is not active; when a firewall signing
            in with passkeys keeps them in its session and keeps none; or when
            it counts options asked and no ``StorageInterface`` service is
            there to count in.
    """
    config = builder.get_extension_config(WebauthnConfig)
    cached = isinstance(config.options_storage, CacheOptionsStorageConfig)
    if cached and not bundle_active(builder, "cache"):
        raise InvalidConfigurationError(_NO_CACHE_BUNDLE)
    storage_registered = builder.has(StorageInterface)
    for name, firewall in builder.get_extension_config(SecurityConfig).firewalls.items():
        for settings in firewall.authenticators:
            if not isinstance(settings, WebauthnAuthenticatorConfig):
                continue
            if firewall.stateless and not cached:
                raise InvalidConfigurationError(
                    f'The firewall "{name}" is stateless, and the setting "options_storage" keeps '
                    "pending passkey options in the session, which it keeps none of; keep them in "
                    "a cache pool — options_storage=CacheOptionsStorageConfig() — or set "
                    "stateless=False."
                )
            if settings.options_throttling is not None and not storage_registered:
                raise InvalidConfigurationError(
                    f'The passkey sign-in of the firewall "{name}" counts each client\'s requests '
                    'for options under "options_throttling", in the application\'s '
                    "StorageInterface service, and none is registered; register one, as login "
                    "throttling needs — or set options_throttling=None."
                )
