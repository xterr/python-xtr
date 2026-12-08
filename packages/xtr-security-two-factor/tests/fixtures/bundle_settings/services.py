"""The application's own classes, named by the settings or found by the scan.

The classes the settings name are plain: the bundle registers them, and the
container builds each from its constructor. The providers are declared on
their classes, and one condition is registered as the application's own
service; the scan finds both.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_dependency_injection import as_service
from xtr_http_foundation import MemorySessionStorage, SessionStorageInterface
from xtr_rate_limiter import InMemoryStorage, StorageInterface

from xtr_security_two_factor import (
    AuthenticationContextInterface,
    IpWhitelistProviderInterface,
    TwoFactorConditionInterface,
    TwoFactorProviderDeciderInterface,
    TwoFactorProviderInterface,
    TwoFactorTokenFactory,
    TwoFactorTokenFactoryInterface,
    TwoFactorTokenInterface,
    as_two_factor_provider,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface

__all__ = [
    "MARKED",
    "OFFICE_NETWORK",
    "EmailProvider",
    "LastProviderFirst",
    "MarkedTokenFactory",
    "OfficeNetworks",
    "SkipsGrace",
    "SkipsHenry",
    "SmsProvider",
    "SmsProviderVariant",
    "fixture_rate_limiter_storage",
    "fixture_session_storage",
]

#: The network the application's own allow list names.
OFFICE_NETWORK: Final = "192.0.2.0/24"

#: The attribute the application's own token factory marks a pending token with.
MARKED: Final = "marked_by_the_application"


class _AnyoneProvider(TwoFactorProviderInterface):
    """A provider every user enrolled in, accepting ``000000``."""

    @override
    async def begin_authentication(self, context: AuthenticationContextInterface) -> bool:
        del context
        return True

    @override
    def needs_preparation(self) -> bool:
        return False

    @override
    async def prepare_authentication(self, user: UserInterface, realm: str) -> None:
        del user, realm

    @override
    async def validate_authentication_code(
        self,
        user: UserInterface,
        authentication_code: str,
        realm: str,
    ) -> bool:
        del user, realm
        return authentication_code == "000000"

    @override
    def get_authentication_method(self) -> str:
        return "otp"


@as_two_factor_provider("sms", method="otp")
class SmsProvider(_AnyoneProvider):
    """Declared under one name: registered by the bundle, under that name."""


class SmsProviderVariant(SmsProvider):
    """A subclass of a declared provider, declared under no name of its own: no provider."""


@final
@as_two_factor_provider("mail", method="otp")
@as_two_factor_provider("email", method="otp")
class EmailProvider(_AnyoneProvider):
    """Declared under two names: one provider, answering to both."""


@final
class OfficeNetworks(IpWhitelistProviderInterface):
    """The application's own allow list."""

    @override
    async def get_whitelisted_ips(self, context: AuthenticationContextInterface) -> Sequence[str]:
        del context
        return (OFFICE_NETWORK,)


@final
class SkipsGrace(TwoFactorConditionInterface):
    """The condition the settings name: ``grace`` signs in without a second step."""

    @override
    async def should_perform_two_factor_authentication(
        self,
        context: AuthenticationContextInterface,
    ) -> bool:
        return context.get_user().get_user_identifier() != "grace"


@final
@as_service
class SkipsHenry(TwoFactorConditionInterface):
    """The application's own registered condition: ``henry`` signs in without a second step.

    It records every user it was asked about, so a test tells whether it was
    asked at all.
    """

    def __init__(self) -> None:
        self.asked: list[str] = []

    @override
    async def should_perform_two_factor_authentication(
        self,
        context: AuthenticationContextInterface,
    ) -> bool:
        identifier = context.get_user().get_user_identifier()
        self.asked.append(identifier)
        return identifier != "henry"


@final
class LastProviderFirst(TwoFactorProviderDeciderInterface):
    """The application's own decider: the provider registered last is asked for first."""

    @override
    async def get_preferred_two_factor_provider(
        self,
        active_providers: Sequence[str],
        token: TwoFactorTokenInterface,
        context: AuthenticationContextInterface,
    ) -> str | None:
        del token, context
        return active_providers[-1] if active_providers else None


@final
class MarkedTokenFactory(TwoFactorTokenFactoryInterface):
    """The application's own token factory: the shipped one's token, marked."""

    def __init__(self) -> None:
        self._factory = TwoFactorTokenFactory()

    @override
    def create(
        self,
        authenticated_token: TokenInterface,
        firewall_name: str,
        provider_names: Sequence[str],
    ) -> TwoFactorTokenInterface:
        token = self._factory.create(authenticated_token, firewall_name, provider_names)
        token.set_attribute(MARKED, value=True)
        return token


@as_service
def fixture_session_storage() -> SessionStorageInterface:
    """The fixture's session storage, in this process's memory."""
    return MemorySessionStorage()


@as_service
def fixture_rate_limiter_storage() -> StorageInterface:
    """The storage the fixture's limits count in, in this process's memory."""
    return InMemoryStorage()
