"""Settling the methods a proof of the second factor is recorded under.

Each provider records the proof of its factor under a method — ``otp`` for a
one-time code — and the trust resolver and the enrolment routes tell a sign-in
that proved its second factor by those methods. Left unset, they are the
methods the registered providers record: the shipped providers' tags name
``otp``, and a provider of the application's own names its own in its tag's
``method``. Set, they must hold every one of those, or a sign-in proving that
provider would count as having proved no second factor — never recent once
the step demands one, unable to manage factors at all.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from xtr_security_core.authentication.authentication_method import AuthenticationMethod

from xtr_security_two_factor.authentication.two_factor_authentication_trust_resolver import (
    TwoFactorAuthenticationTrustResolver,
)
from xtr_security_two_factor.controller._enrollment_guard import EnrollmentGuard
from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)

from .two_factor_config import TwoFactorConfig

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_dependency_injection import ContainerBuilder

__all__ = ["SECOND_FACTOR_METHODS", "settle_second_factor_methods"]

SECOND_FACTOR_METHODS: Final = "second_factor_methods"
"""The argument the trust resolver's and the enrolment guard's factories take the methods by."""

_READERS: Final = (TwoFactorAuthenticationTrustResolver, EnrollmentGuard)
"""The services told the methods a second factor is proven by."""


def settle_second_factor_methods(builder: ContainerBuilder, recorded: Mapping[str, str]) -> None:
    """Hand the trust resolver and the enrolment guard the methods a second factor is proven by.

    Args:
        builder: The container being built, every provider offered.
        recorded: The method each registered provider records, by its name —
            those whose tag names one.

    Raises:
        InvalidConfigurationError: When ``second_factor_methods`` is set and
            leaves out the method a registered provider records, naming the
            provider and the method.
    """
    configured = builder.get_extension_config(TwoFactorConfig).second_factor_methods
    if configured is None:
        methods = tuple(sorted(set(recorded.values()))) or (AuthenticationMethod.ONE_TIME_PASSWORD,)
    else:
        for name, method in recorded.items():
            if method not in configured:
                raise InvalidConfigurationError(
                    f'The setting "second_factor_methods" leaves out "{method}", the method the '
                    f'provider "{name}" records its proof under: a sign-in proving it would '
                    "count as having proved no second factor. Add it, or leave the setting out "
                    "to take the methods the providers record.",
                )
        methods = configured
    for reader in _READERS:
        _ = builder.get_definition(reader).set_argument(SECOND_FACTOR_METHODS, methods)
