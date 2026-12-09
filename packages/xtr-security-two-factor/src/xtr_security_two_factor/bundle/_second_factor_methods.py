"""Settling the methods a proof of the second factor is recorded under.

Each provider records the proof of its factor under a method — ``otp`` for a
one-time code — and the trust resolver and the enrolment routes tell a sign-in
that proved its second factor by those methods. Every provider declares its
method — in ``@as_two_factor_provider(alias, method=...)``, or the ``method``
of its tag — so left unset, they are the methods the registered providers
declare: ``otp`` for both shipped ones, none at all when no provider is
registered. A backup code is a second factor too, recorded as ``otp`` whatever
the providers declare, so while backup codes are offered the methods hold
``otp`` as well. Set, they must hold every one of those, or a sign-in proving
that provider — or a backup code — would count as having proved no second
factor — never recent once the step demands one, unable to manage factors at
all.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from xtr_security_two_factor.authentication.two_factor_authentication_trust_resolver import (
    TwoFactorAuthenticationTrustResolver,
)
from xtr_security_two_factor.controller._enrollment_guard import EnrollmentGuard
from xtr_security_two_factor.enrollment.two_factor_change_guard import TwoFactorChangeGuard
from xtr_security_two_factor.event_listener.check_backup_code_listener import BACKUP_CODE_METHOD
from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)

from .two_factor_config import TwoFactorConfig

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_dependency_injection import ContainerBuilder

__all__ = ["SECOND_FACTOR_METHODS", "settle_second_factor_methods"]

SECOND_FACTOR_METHODS: Final = "second_factor_methods"
"""The argument the trust resolver's and the two guards' factories take the methods by."""

_READERS: Final = (TwoFactorAuthenticationTrustResolver, EnrollmentGuard, TwoFactorChangeGuard)
"""The services told the methods a second factor is proven by."""


def settle_second_factor_methods(builder: ContainerBuilder, recorded: Mapping[str, str]) -> None:
    """Hand the trust resolver and the two guards the methods a second factor is proven by.

    Args:
        builder: The container being built, every provider offered.
        recorded: The method each registered provider declares, by its name.

    Raises:
        InvalidConfigurationError: When ``second_factor_methods`` is set and
            leaves out the method a registered provider records, naming the
            provider and the method; or, while backup codes are offered, the
            method a backup code records, naming backup codes.
    """
    config = builder.get_extension_config(TwoFactorConfig)
    backup_codes = (BACKUP_CODE_METHOD,) if config.backup_codes.enabled else ()
    configured = config.second_factor_methods
    if configured is None:
        methods = tuple(sorted({*recorded.values(), *backup_codes}))
    else:
        for name, method in recorded.items():
            if method not in configured:
                raise InvalidConfigurationError(
                    f'The setting "second_factor_methods" leaves out "{method}", the method the '
                    f'provider "{name}" records its proof under: a sign-in proving it would '
                    "count as having proved no second factor. Add it, or leave the setting out "
                    "to take the methods the providers record.",
                )
        for method in backup_codes:
            if method not in configured:
                raise InvalidConfigurationError(
                    f'The setting "second_factor_methods" leaves out "{method}", the method a '
                    "backup code records its proof under (backup_codes.enabled=True): a sign-in "
                    "proving one would count as having proved no second factor. Add it, or leave "
                    "the setting out.",
                )
        methods = configured
    for reader in _READERS:
        _ = builder.get_definition(reader).set_argument(SECOND_FACTOR_METHODS, methods)
