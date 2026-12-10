"""Telling a client speaking JSON that its sign-in is finished."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_http.authentication.authentication_success_handler_interface import (
    AuthenticationSuccessHandlerInterface,
)
from xtr_security_http.util import json_response

if TYPE_CHECKING:
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_http_message_contracts.factory import ResponseFactoryInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface

__all__ = ["JsonAuthenticationSuccessHandler"]


@final
class JsonAuthenticationSuccessHandler(AuthenticationSuccessHandlerInterface):
    """Answers a finished sign-in with ``200`` and ``{"two_factor_complete": true}``.

    A client speaking JSON has no page to be sent back to: it learns that the
    step is complete, and goes on with the session it now holds.
    """

    __slots__ = ("_response_factory",)

    def __init__(self, response_factory: ResponseFactoryInterface) -> None:
        """Record the factory the answer is built with.

        Args:
            response_factory: Builds the answer, so the handler names no class.
        """
        self._response_factory = response_factory

    @override
    async def on_authentication_success(
        self,
        request: ServerRequestInterface,
        token: TokenInterface,
    ) -> ResponseInterface:
        """Answer that the second step is complete."""
        del request, token
        return await json_response(self._response_factory, 200, {"two_factor_complete": True})
