"""A bearer token naming its user, a user store that is down, and a log a test reads back."""

from __future__ import annotations

from typing import Final, final, override

from xtr_dependency_injection import as_service
from xtr_logging import HandlerInterface, TestHandler
from xtr_security_core.user.user_interface import UserInterface
from xtr_security_core.user.user_provider_interface import UserProviderInterface
from xtr_security_http import UserBadge
from xtr_security_http.access_token.access_token_handler_interface import (
    AccessTokenHandlerInterface,
)

__all__ = ["CAPTURED", "DownUserProvider", "NamingTokenHandler", "capture_handler"]

CAPTURED: Final[list[TestHandler]] = []
"""Every capture handler built, newest last."""


@final
@as_service
class DownUserProvider(UserProviderInterface):
    """A user store that cannot be reached: every load fails, with no security error."""

    __slots__ = ()

    @override
    async def load_user_by_identifier(self, identifier: str) -> UserInterface:
        """Fail the way a store that is down does."""
        raise RuntimeError(f"the user store is down; {identifier!r} cannot be loaded")

    @override
    async def refresh_user(self, user: UserInterface) -> UserInterface:
        """Return ``user`` unchanged: the fixture's firewall is stateless."""
        return user

    @override
    def supports_class(self, user_class: type) -> bool:
        """Support every user: this store never hands one out anyway."""
        del user_class
        return True


@final
@as_service
class NamingTokenHandler(AccessTokenHandlerInterface):
    """Reads a bearer token as the identifier it names, leaving the load to the firewall."""

    __slots__ = ()

    @override
    async def get_user_badge_from(self, access_token: str) -> UserBadge:
        """Return a badge naming the token's identifier, with no loader of its own."""
        return UserBadge(access_token)


@as_service(qualifier="capture")
def capture_handler() -> HandlerInterface:
    """Build the handler every log record lands in, keeping it for the test."""
    handler = TestHandler()
    CAPTURED.append(handler)
    return handler
