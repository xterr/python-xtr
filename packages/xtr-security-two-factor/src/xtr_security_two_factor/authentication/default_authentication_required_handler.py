"""Sending a pending sign-in to the code form, keeping the page it was heading for."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_security_http.parked_session import parked_session_of
from xtr_security_http.util import save_target_path

from .authentication_required_handler_interface import AuthenticationRequiredHandlerInterface

if TYPE_CHECKING:
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_http.http_utils import HttpUtils

__all__ = ["DefaultAuthenticationRequiredHandler"]

#: The header a browser's background request names itself with.
_REQUESTED_WITH: Final = "X-Requested-With"


@final
class DefaultAuthenticationRequiredHandler(AuthenticationRequiredHandlerInterface):
    """Redirects a pending sign-in to the code form, keeping where it was heading.

    The page a pending sign-in asked for is kept on the session, under the
    firewall's name, so the finished sign-in returns there — but only for a
    plain ``GET``: returning to it repeats the very request, which changes
    nothing, whereas a submitted form would be submitted twice. A browser's
    background request is not kept either — its return trip is its script's
    own — and neither is the check path, which a sign-in owing several codes
    is sent on from.
    """

    __slots__ = ("_auth_form_path", "_check_path", "_firewall_name", "_http_utils")

    def __init__(
        self,
        http_utils: HttpUtils,
        firewall_name: str,
        *,
        auth_form_path: str,
        check_path: str,
    ) -> None:
        """Record the URI machinery, the firewall and the step's two paths.

        Args:
            http_utils: Matches the check path and builds the redirect.
            firewall_name: The firewall the kept page is the return trip of.
            auth_form_path: The path of the page the code form is rendered at.
            check_path: The path the code form is submitted to.
        """
        self._http_utils = http_utils
        self._firewall_name = firewall_name
        self._auth_form_path = auth_form_path
        self._check_path = check_path

    @override
    async def on_authentication_required(
        self,
        request: ServerRequestInterface,
        token: TokenInterface,
    ) -> ResponseInterface:
        """Keep the page a plain ``GET`` asked for, and redirect to the code form."""
        del token
        if self._returns_to(request):
            session = parked_session_of(request)
            if session is not None:
                await save_target_path(session, self._firewall_name, str(request.get_uri()))
        return self._http_utils.create_redirect_response(request, self._auth_form_path)

    def _returns_to(self, request: ServerRequestInterface) -> bool:
        """Tell whether the finished sign-in may return to the page ``request`` asked for."""
        return (
            request.get_method() == "GET"
            and request.get_header_line(_REQUESTED_WITH) != "XMLHttpRequest"
            and not self._http_utils.check_request_path(request, self._check_path)
        )
