"""The three answers of the second step, each with a status of its own."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_http_message.factory import HttpFactory
from xtr_security_http.authentication.authentication_failure_handler_interface import (
    AuthenticationFailureHandlerInterface,
)
from xtr_security_http.authentication.authentication_success_handler_interface import (
    AuthenticationSuccessHandlerInterface,
)

from xtr_security_two_factor.authentication.authentication_required_handler_interface import (
    AuthenticationRequiredHandlerInterface,
)

if TYPE_CHECKING:
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.exception import AuthenticationError

__all__ = ["FAILED", "FINISHED", "OWED", "Answers"]

#: The status a finished sign-in is answered with.
FINISHED: Final = 200

#: The status a sign-in still owing a code is answered with.
OWED: Final = 401

#: The status a code that failed is answered with.
FAILED: Final = 403


@final
class Answers(
    AuthenticationSuccessHandlerInterface,
    AuthenticationFailureHandlerInterface,
    AuthenticationRequiredHandlerInterface,
):
    """Answers each outcome with a status of its own, noting each answer it gives.

    A test tells the outcomes apart by the status, and reads the order the
    answers were given in — beside the events announced around them — from
    the list it hands over.
    """

    def __init__(self, noted: list[object] | None = None) -> None:
        """Note every answer in ``noted``, or in a list of its own."""
        self.noted: list[object] = noted if noted is not None else []

    @override
    async def on_authentication_success(
        self,
        request: ServerRequestInterface,
        token: TokenInterface,
    ) -> ResponseInterface:
        self.noted.append("success handler")
        return HttpFactory().create_response(FINISHED)

    @override
    async def on_authentication_failure(
        self,
        request: ServerRequestInterface,
        error: AuthenticationError,
    ) -> ResponseInterface:
        self.noted.append("failure handler")
        return HttpFactory().create_response(FAILED)

    @override
    async def on_authentication_required(
        self,
        request: ServerRequestInterface,
        token: TokenInterface,
    ) -> ResponseInterface:
        self.noted.append("required handler")
        return HttpFactory().create_response(OWED)
