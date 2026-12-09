"""The refusals a firewall's passkey sign-in is checked against once the container is complete."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final

import pytest
from xtr_rate_limiter.storage.storage_interface import StorageInterface
from xtr_security.bundle import FirewallConfig, SecurityConfig

from xtr_security_webauthn.bundle import (
    CacheOptionsStorageConfig,
    WebauthnAuthenticatorConfig,
    WebauthnConfig,
)
from xtr_security_webauthn.bundle._refusals import refuse_unservable_firewalls
from xtr_security_webauthn.exception import InvalidConfigurationError

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder


@final
class _Builder:
    """What the refusals read of a build: its bundles, its configurations, its services."""

    def __init__(self, config: WebauthnConfig, *, bundles: tuple[str, ...]) -> None:
        self._config = config
        self._bundles = dict.fromkeys(bundles, object)
        self._security = SecurityConfig(
            firewalls={
                "api": FirewallConfig(
                    pattern=r"^/api",
                    stateless=True,
                    authenticators=(WebauthnAuthenticatorConfig(),),
                )
            }
        )

    def has_parameter(self, name: str) -> bool:
        return name == "kernel.bundles"

    def get_parameter(self, name: str) -> object:
        del name
        return self._bundles

    def get_extension_config(self, bundle: type) -> object:
        return self._config if bundle is WebauthnConfig else self._security

    def has(self, service: type) -> bool:
        return service is StorageInterface

    def as_builder(self) -> ContainerBuilder:
        return cast("ContainerBuilder", cast("object", self))


def test_options_in_a_cache_pool_with_no_cache_bundle_are_refused() -> None:
    builder = _Builder(WebauthnConfig(options_storage=CacheOptionsStorageConfig()), bundles=())

    with pytest.raises(InvalidConfigurationError, match="cache bundle"):
        refuse_unservable_firewalls(builder.as_builder())


def test_options_in_a_cache_pool_serve_a_stateless_firewall() -> None:
    builder = _Builder(
        WebauthnConfig(options_storage=CacheOptionsStorageConfig()), bundles=("cache",)
    )

    refuse_unservable_firewalls(builder.as_builder())


def test_options_in_the_session_of_a_stateless_firewall_are_refused() -> None:
    builder = _Builder(WebauthnConfig(), bundles=("cache",))

    with pytest.raises(InvalidConfigurationError, match='"api" is stateless'):
        refuse_unservable_firewalls(builder.as_builder())
