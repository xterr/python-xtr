"""A decoration of the trust resolver, aimed at the interface its readers ask for."""

from __future__ import annotations

from typing import Annotated

from xtr_dependency_injection import AutowireDecorated, as_decorator
from xtr_security_core.authentication.authentication_trust_resolver_interface import (
    AuthenticationTrustResolverInterface,
)

from xtr_security_two_factor.authentication.two_factor_authentication_trust_resolver import (
    TwoFactorAuthenticationTrustResolver,
)

__all__ = ["two_factor_authentication_trust_resolver"]


@as_decorator(AuthenticationTrustResolverInterface)
def two_factor_authentication_trust_resolver(
    authentication_trust_resolver: Annotated[
        AuthenticationTrustResolverInterface,
        AutowireDecorated(),
    ],
) -> TwoFactorAuthenticationTrustResolver:
    """Decorate the resolver its readers ask for."""
    return TwoFactorAuthenticationTrustResolver(authentication_trust_resolver)
