"""A bundle registering the second step's factory through the security bundle's seam."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_dependency_injection import Bundle, NoConfig, as_bundle, required_bundle
from xtr_security.bundle import SecurityBundle, add_authenticator_factory

from xtr_security_two_factor.factory import TwoFactorFactory

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder

__all__ = ["TwoFactorFirewallsBundle"]


@final
@required_bundle(SecurityBundle)
@as_bundle("two_factor_firewalls")
class TwoFactorFirewallsBundle(Bundle[NoConfig]):
    """Prepends the ``two_factor`` factory onto security, as the package's own bundle will."""

    @override
    def prepend_extension(self, builder: ContainerBuilder) -> None:
        builder.prepend_extension_config("security", add_authenticator_factory(TwoFactorFactory()))
