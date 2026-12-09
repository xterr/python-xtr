"""Telling a client speaking JSON that a code is still owed, and for which providers."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_http.util import json_response

from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
    TwoFactorTokenInterface,
)

from .authentication_required_handler_interface import AuthenticationRequiredHandlerInterface

if TYPE_CHECKING:
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_http_message_contracts.factory import ResponseFactoryInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface

__all__ = ["JsonAuthenticationRequiredHandler"]


@final
class JsonAuthenticationRequiredHandler(AuthenticationRequiredHandlerInterface):
    """Answers a pending sign-in with ``401`` naming the providers it still owes a code for.

    The body is ``{"error": "two_factor_required", "providers": [...]}``, the
    provider asked for now first, so a client knows which code to ask its user
    for and which others it may offer instead.
    """

    __slots__ = ("_response_factory",)

    def __init__(self, response_factory: ResponseFactoryInterface) -> None:
        """Record the factory the answer is built with.

        Args:
            response_factory: Builds the answer, so the handler names no class.
        """
        self._response_factory = response_factory

    @override
    async def on_authentication_required(
        self,
        request: ServerRequestInterface,
        token: TokenInterface,
    ) -> ResponseInterface:
        """Answer that a code is owed, naming the providers the pending token waits on."""
        del request
        providers = (
            list(token.get_two_factor_providers())
            if isinstance(token, TwoFactorTokenInterface)
            else []
        )
        return await json_response(
            self._response_factory,
            401,
            {"error": "two_factor_required", "providers": providers},
        )
