"""A bundle registering the fixture's providers, each tagged under its name.

A bundle of the application's own tags a provider by hand, the way a provider
registered by a factory — not declared on its class — joins the second step.
``totp`` is the one ``ada`` enrolled in; ``sms`` is one nobody did, until a
test hands the application another.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_dependency_injection import Bundle, NoConfig, as_bundle, required_bundle
from xtr_security_core.authentication.authentication_method import AuthenticationMethod

from tests.support.providers import FakeProvider
from xtr_security_two_factor.decorator import TWO_FACTOR_PROVIDER_TAG

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

__all__ = ["SMS_CODE", "FakeProvidersBundle"]

#: The code the ``sms`` provider accepts.
SMS_CODE: Final = "654321"


def _totp() -> FakeProvider:
    """The provider ``ada`` enrolled in."""
    return FakeProvider()


def _sms() -> FakeProvider:
    """A provider nobody enrolled in."""
    return FakeProvider(SMS_CODE, enrolled=(), method=AuthenticationMethod.SMS)


@final
@required_bundle("xtr_security_two_factor.bundle:TwoFactorBundle")
@as_bundle("fake_two_factor_providers")
class FakeProvidersBundle(Bundle[NoConfig]):
    """Registers the fixture's two providers, ``totp`` first."""

    @override
    def load_extension(
        self,
        config: NoConfig,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
    ) -> None:
        del config, builder
        for name, provider, method in (
            ("totp", _totp, AuthenticationMethod.ONE_TIME_PASSWORD),
            ("sms", _sms, AuthenticationMethod.SMS),
        ):
            _ = services.set(provider, qualifier=name).add_tag(
                TWO_FACTOR_PROVIDER_TAG,
                alias=name,
                method=method,
            )
