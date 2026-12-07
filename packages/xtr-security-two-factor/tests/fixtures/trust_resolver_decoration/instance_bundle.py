"""The trust resolver registered as an instance, as the security bundle does without a clock."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_dependency_injection import Bundle, NoConfig, as_bundle
from xtr_security_core.authentication.authentication_trust_resolver import (
    AuthenticationTrustResolver,
)
from xtr_security_core.authentication.authentication_trust_resolver_interface import (
    AuthenticationTrustResolverInterface,
)

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

__all__ = ["InstanceTrustResolverBundle"]


@final
@as_bundle("instance_trust_resolver")
class InstanceTrustResolverBundle(Bundle[NoConfig]):
    """Registers the core resolver as an instance under its class, the interface its alias."""

    @override
    def load_extension(
        self,
        config: NoConfig,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
    ) -> None:
        del config, builder
        _ = services.instance(AuthenticationTrustResolver())
        services.alias(AuthenticationTrustResolverInterface, AuthenticationTrustResolver)
