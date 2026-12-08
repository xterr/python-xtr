"""Sending a code that failed back to the code form."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_http.authentication.authentication_failure_handler_interface import (
    AuthenticationFailureHandlerInterface,
)
from xtr_security_http.parked_session import parked_session_of
from xtr_security_http.security_request_attributes import SecurityRequestAttributes
from xtr_security_http.session.authentication_error_serializer import (
    authentication_error_to_session,
)

if TYPE_CHECKING:
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_security_core.exception import AuthenticationError
    from xtr_security_http.http_utils import HttpUtils

__all__ = ["DefaultAuthenticationFailureHandler"]


@final
class DefaultAuthenticationFailureHandler(AuthenticationFailureHandlerInterface):
    """Redirects a code that failed back to the code form, keeping the error for it.

    The error is kept on the session under the key a page reads the last
    error by, as the JSON envelope of its public half — the form explains what
    went wrong without the internal message ever leaving the process.
    """

    __slots__ = ("_auth_form_path", "_http_utils")

    def __init__(self, http_utils: HttpUtils, *, auth_form_path: str) -> None:
        """Record the URI machinery and the code form's path.

        Args:
            http_utils: Builds the redirect.
            auth_form_path: The path of the page the code form is rendered at.
        """
        self._http_utils = http_utils
        self._auth_form_path = auth_form_path

    @override
    async def on_authentication_failure(
        self,
        request: ServerRequestInterface,
        error: AuthenticationError,
    ) -> ResponseInterface:
        """Keep the error for the form, and redirect to it."""
        session = parked_session_of(request)
        if session is not None:
            await session.set(
                SecurityRequestAttributes.AUTHENTICATION_ERROR,
                authentication_error_to_session(error),
            )
        return self._http_utils.create_redirect_response(request, self._auth_form_path)
