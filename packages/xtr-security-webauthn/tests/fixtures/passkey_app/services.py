"""The application's storages, and the answers of a sign-in an environment gives each request.

The sessions and the counts of options asked are kept in this process. The two
answers are services of the request, answering only where an environment names
them; each records the instance that answered in :data:`ANSWERED_BY`.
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
    from xtr_security_core.exception import AuthenticationError

__all__ = [
    "ANSWERED_BY",
    "ScopedRefusal",
    "ScopedSignInAnswer",
    "rate_limiter_storage",
    "session_storage",
]

#: Each answer given, in order: its kind and the instance that gave it.
ANSWERED_BY: Final[list[tuple[str, object]]] = []


@as_service
def session_storage() -> SessionStorageInterface:
    """Keep the sessions — pending options among them — in this process."""
    return MemorySessionStorage()


@as_service
def rate_limiter_storage() -> StorageInterface:
    """Count each client's requests for options in this process."""
    return InMemoryStorage()


@final
@as_service(lifetime="scoped")
class ScopedSignInAnswer:
    """Answers a sign-in ``299``, one instance built for each request."""

    async def on_authentication_success(
        self, request: ServerRequestInterface, token: TokenInterface
    ) -> ResponseInterface:
        """Record which instance answered, and answer ``299``."""
        del request, token
        ANSWERED_BY.append(("signed_in", self))
        return ResponseFactory().create_response(299)


@final
@as_service(lifetime="scoped")
class ScopedRefusal:
    """Answers a refused sign-in ``498``, one instance built for each request."""

    async def on_authentication_failure(
        self, request: ServerRequestInterface, error: AuthenticationError
    ) -> ResponseInterface:
        """Record which instance answered, and answer ``498``."""
        del request, error
        ANSWERED_BY.append(("refused", self))
        return ResponseFactory().create_response(498)
