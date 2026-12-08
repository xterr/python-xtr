"""Bundles tagging providers by hand: once without a name, once twice under one name."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_dependency_injection import Bundle, NoConfig, as_bundle

from tests.fixtures.tagged_services.silent import SilentProvider
from xtr_security_two_factor.decorator import TWO_FACTOR_PROVIDER_TAG

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

__all__ = [
    "MethodNamingProviderBundle",
    "MethodlessProviderBundle",
    "NamelessProviderBundle",
    "PasswordMethodProviderBundle",
    "TwiceTaggedProviderBundle",
]


@final
@as_bundle("nameless_provider")
class NamelessProviderBundle(Bundle[NoConfig]):
    """Tags a provider with no name a pending token could wait on it by."""

    @override
    def load_extension(
        self,
        config: NoConfig,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
    ) -> None:
        del config, builder
        _ = services.set(SilentProvider).add_tag(TWO_FACTOR_PROVIDER_TAG)


@final
@as_bundle("twice_tagged_provider")
class TwiceTaggedProviderBundle(Bundle[NoConfig]):
    """Tags one provider twice under the same name."""

    @override
    def load_extension(
        self,
        config: NoConfig,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
    ) -> None:
        del config, builder
        _ = (
            services.set(SilentProvider)
            .add_tag(TWO_FACTOR_PROVIDER_TAG, alias="sms", method="sms")
            .add_tag(TWO_FACTOR_PROVIDER_TAG, alias="sms", method="sms")
        )


@final
@as_bundle("method_naming_provider")
class MethodNamingProviderBundle(Bundle[NoConfig]):
    """Tags a provider with the method it records its proof under."""

    @override
    def load_extension(
        self,
        config: NoConfig,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
    ) -> None:
        del config, builder
        _ = services.set(SilentProvider).add_tag(TWO_FACTOR_PROVIDER_TAG, alias="sms", method="sms")


@final
@as_bundle("methodless_provider")
class MethodlessProviderBundle(Bundle[NoConfig]):
    """Tags a provider with its name and no method its proof is recorded under."""

    @override
    def load_extension(
        self,
        config: NoConfig,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
    ) -> None:
        del config, builder
        _ = services.set(SilentProvider).add_tag(TWO_FACTOR_PROVIDER_TAG, alias="sms")


@final
@as_bundle("password_method_provider")
class PasswordMethodProviderBundle(Bundle[NoConfig]):
    """Tags a provider as recording its proof under the method a password records."""

    @override
    def load_extension(
        self,
        config: NoConfig,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
    ) -> None:
        del config, builder
        _ = services.set(SilentProvider).add_tag(TWO_FACTOR_PROVIDER_TAG, alias="sms", method="pwd")
