"""The services the served fixture registers: its users, its tokens and its sessions."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_dependency_injection import as_service

# Read at runtime: the container keys the storage by the factory's return annotation.
from xtr_http_foundation import MemorySessionStorage, SessionStorageInterface
from xtr_security_core import InMemoryUser
from xtr_security_core.user.user_provider_interface import UserProviderInterface
from xtr_security_http import UserBadge
from xtr_security_http.access_token.access_token_handler_interface import (
    AccessTokenHandlerInterface,
)
from xtr_security_http.exception import InvalidAccessTokenError

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["FixtureTokenHandler", "FixtureUserProvider", "fixture_session_storage"]

_ROLES = {"alice": ["ROLE_USER"], "root": ["ROLE_USER", "ROLE_ADMIN"]}


@final
@as_service
class FixtureUserProvider(UserProviderInterface):
    """Loads the fixture's users, with their roles, by identifier."""

    __slots__ = ()

    @override
    async def load_user_by_identifier(self, identifier: str) -> UserInterface:
        return InMemoryUser(identifier, roles=_ROLES.get(identifier, []))

    @override
    async def refresh_user(self, user: UserInterface) -> UserInterface:
        return user

    @override
    def supports_class(self, user_class: type) -> bool:
        return issubclass(user_class, InMemoryUser)


@final
@as_service
class FixtureTokenHandler(AccessTokenHandlerInterface):
    """Reads a bearer token as the identifier of the user it authenticates."""

    __slots__ = ()

    @override
    async def get_user_badge_from(self, access_token: str) -> UserBadge:
        if access_token not in _ROLES:
            raise InvalidAccessTokenError("The token is not known.")

        def load(identifier: str) -> UserInterface:
            return InMemoryUser(identifier, roles=_ROLES[identifier])

        return UserBadge(access_token, user_loader=load)


@as_service
def fixture_session_storage() -> SessionStorageInterface:
    """The fixture's session storage: in memory, as a test's own backend."""
    return MemorySessionStorage()
