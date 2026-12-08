"""What answers a pending sign-in that still owes a code."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface

__all__ = ["AuthenticationRequiredHandlerInterface"]


@runtime_checkable
class AuthenticationRequiredHandlerInterface(Protocol):
    """Turns a request a pending sign-in made into the way to the code form.

    Asked whenever a code is still owed: a pending sign-in reached a path
    that waits for the second factor, or a code proved one provider of
    several and the next one is asked for. A browser is sent to the form; a
    client speaking JSON is told a code is needed, and for which providers.
    """

    async def on_authentication_required(
        self,
        request: ServerRequestInterface,
        token: TokenInterface,
    ) -> ResponseInterface:
        """Answer ``request``, made by the pending sign-in ``token`` stands for."""
        ...
