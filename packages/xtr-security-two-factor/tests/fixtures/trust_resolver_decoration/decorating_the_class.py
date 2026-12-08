"""A decoration of the trust resolver, aimed at the class the resolver is registered under."""

from __future__ import annotations

from typing import Annotated

from xtr_dependency_injection import AutowireDecorated, as_decorator
from xtr_security_core.authentication.authentication_trust_resolver import (
    AuthenticationTrustResolver,
)

from xtr_security_two_factor.authentication.two_factor_authentication_trust_resolver import (
    TwoFactorAuthenticationTrustResolver,
)

__all__ = ["two_factor_authentication_trust_resolver"]


@as_decorator(AuthenticationTrustResolver)
def two_factor_authentication_trust_resolver(
    authentication_trust_resolver: Annotated[AuthenticationTrustResolver, AutowireDecorated()],
) -> TwoFactorAuthenticationTrustResolver:
    """Decorate the resolver registered under its class."""
    return TwoFactorAuthenticationTrustResolver(authentication_trust_resolver)
