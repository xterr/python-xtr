"""The passkey sign-in of a firewall without a login page: an entry point only standing in."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_http.entry_point.fallback_authentication_entry_point_interface import (
    FallbackAuthenticationEntryPointInterface,
)
from xtr_security_http.util import json_response

from .webauthn_authenticator import WebauthnAuthenticator

if TYPE_CHECKING:
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_security_core.exception import AuthenticationError

__all__ = ["FallbackWebauthnAuthenticator"]


@final
class FallbackWebauthnAuthenticator(
    WebauthnAuthenticator, FallbackAuthenticationEntryPointInterface
):
    """Signs users in as a passkey firewall does, answering an unauthenticated request ``401``.

    Without a login page there is nowhere to send the caller: a script starts
    the sign-in itself. So an unauthenticated request is answered in JSON,
    and the firewall keeps no target path for it — and a real entry point of
    the firewall, a login form say, wins over this one.
    """

    __slots__ = ()

    @override
    async def start(
        self,
        request: ServerRequestInterface,
        error: AuthenticationError | None = None,
    ) -> ResponseInterface:
        """Answer ``401`` in JSON: a sign-in is required, and the script starts it."""
        del request, error
        document = {"error": "authentication_required"}
        return await json_response(self._response_factory, 401, document)
