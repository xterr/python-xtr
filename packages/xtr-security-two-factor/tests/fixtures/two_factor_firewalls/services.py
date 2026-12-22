"""The services the fixture registers: the stores it keeps, and a required handler of its own.

The session storage is the application's to register — the security bundle
never builds one on its behalf — and so is the storage the codes are counted
in. Everything the second step shares is the bundle's. The required handler is
a service of the request, answering only where an environment names it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final

from xtr_dependency_injection import as_service
from xtr_http_foundation import MemorySessionStorage, SessionStorageInterface
from xtr_http_kernel.bridge import ResponseFactory
from xtr_rate_limiter import InMemoryStorage, StorageInterface

if TYPE_CHECKING:
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface

__all__ = [
    "ANSWERED_BY",
    "ScopedRequiredHandler",
    "fixture_rate_limiter_storage",
    "fixture_session_storage",
]

#: The instance of :class:`ScopedRequiredHandler` that answered each time, in order.
ANSWERED_BY: Final[list[object]] = []


@final
@as_service(lifetime="scoped")
class ScopedRequiredHandler:
    """Sends a pending sign-in to the code form, one instance built for each request."""

    async def on_authentication_required(
        self,
        request: ServerRequestInterface,
        token: TokenInterface,
    ) -> ResponseInterface:
        """Record which instance answered, and redirect to the code form."""
        del request, token
        ANSWERED_BY.append(self)
        return ResponseFactory().create_response(302).with_header("Location", "/2fa")


@as_service
def fixture_session_storage() -> SessionStorageInterface:
    """The fixture's session storage, in this process's memory."""
    return MemorySessionStorage()


@as_service
def fixture_rate_limiter_storage() -> StorageInterface:
    """The storage the fixture's limits count in, in this process's memory."""
    return InMemoryStorage()
