"""The services the fixture registers: the stores it keeps, and what the second step shares.

The package's own bundle registers the shared services of the step once it
exists; until then the fixture does, as an application might by hand.
"""

from __future__ import annotations

from xtr_dependency_injection import as_service
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_http_foundation import MemorySessionStorage, SessionStorageInterface
from xtr_rate_limiter import InMemoryStorage, StorageInterface

from tests.support.providers import FakeProvider
from xtr_security_two_factor.authentication.token.two_factor_token_factory import (
    TwoFactorTokenFactory,
)
from xtr_security_two_factor.authentication_context_factory import AuthenticationContextFactory
from xtr_security_two_factor.authentication_context_factory_interface import (
    AuthenticationContextFactoryInterface,
)
from xtr_security_two_factor.condition.authenticated_token_condition import (
    AuthenticatedTokenCondition,
)
from xtr_security_two_factor.condition.two_factor_condition_registry import (
    TwoFactorConditionRegistry,
)
from xtr_security_two_factor.provider.two_factor_provider_decider import (
    TwoFactorProviderDecider,
)
from xtr_security_two_factor.provider.two_factor_provider_initiator import (
    TwoFactorProviderInitiator,
)
from xtr_security_two_factor.provider.two_factor_provider_registry import (
    TwoFactorProviderRegistry,
)

__all__ = [
    "authentication_context_factory",
    "fixture_rate_limiter_storage",
    "fixture_session_storage",
    "two_factor_condition_registry",
    "two_factor_provider_initiator",
    "two_factor_provider_registry",
]


@as_service
def fixture_session_storage() -> SessionStorageInterface:
    """The fixture's session storage, in this process's memory."""
    return MemorySessionStorage()


@as_service
def fixture_rate_limiter_storage() -> StorageInterface:
    """The storage the fixture's limits count in, in this process's memory."""
    return InMemoryStorage()


@as_service
def two_factor_provider_registry() -> TwoFactorProviderRegistry:
    """The one provider of the fixture: a code ``ada`` enrolled in."""
    return TwoFactorProviderRegistry({"totp": FakeProvider()})


@as_service
def two_factor_condition_registry(
    event_dispatcher: EventDispatcherInterface,
) -> TwoFactorConditionRegistry:
    """The conditions a second step must meet: a first factor of the kinds that ask for one."""
    return TwoFactorConditionRegistry([AuthenticatedTokenCondition()], event_dispatcher)


@as_service
def two_factor_provider_initiator(
    two_factor_provider_registry: TwoFactorProviderRegistry,
) -> TwoFactorProviderInitiator:
    """The initiator holding a first factor's token back when its user enrolled."""
    return TwoFactorProviderInitiator(
        two_factor_provider_registry,
        TwoFactorTokenFactory(),
        TwoFactorProviderDecider(),
    )


@as_service
def authentication_context_factory() -> AuthenticationContextFactoryInterface:
    """The factory of the first factor's context."""
    return AuthenticationContextFactory()
