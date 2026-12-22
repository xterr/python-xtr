"""Sending a finished sign-in where it was heading."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_http.authentication.authentication_success_handler_interface import (
    AuthenticationSuccessHandlerInterface,
)
from xtr_security_http.parked_session import parked_session_of
from xtr_security_http.security_request_attributes import SecurityRequestAttributes
from xtr_security_http.util import get_target_path, is_same_origin, remove_target_path

if TYPE_CHECKING:
    from xtr_http_foundation.session import SessionInterface
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_http.http_utils import HttpUtils

__all__ = ["DefaultAuthenticationSuccessHandler"]


@final
class DefaultAuthenticationSuccessHandler(AuthenticationSuccessHandlerInterface):
    """Redirects a finished sign-in to the page it was heading for, or the default target.

    The page is the one kept on the session under the firewall's name — by
    the step when it sent the pending sign-in to the code form, or by the
    firewall when it sent the caller to the first factor — and it is removed
    as it is followed: a return trip happens once. Without one, or when the
    default target always wins, the sign-in goes to the default target. The
    error a code that failed before left for the form is dropped: the form is
    done with.

    A kept page is followed only on the request's own origin: the step and
    the firewall keep the URI the request itself asked for, but the session
    is one more place a value can be planted, and a foreign one is removed
    and passed over for the default target. The default target is the
    application's own word, and may name another origin.
    """

    __slots__ = (
        "_always_use_default_target_path",
        "_default_target_path",
        "_firewall_name",
        "_http_utils",
    )

    def __init__(
        self,
        http_utils: HttpUtils,
        firewall_name: str,
        *,
        default_target_path: str,
        always_use_default_target_path: bool,
    ) -> None:
        """Record the URI machinery, the firewall and the default target.

        Args:
            http_utils: Builds the redirect.
            firewall_name: The firewall the kept page is the return trip of.
            default_target_path: Where the sign-in goes when no page was kept.
            always_use_default_target_path: Whether it always goes there.
        """
        self._http_utils = http_utils
        self._firewall_name = firewall_name
        self._default_target_path = default_target_path
        self._always_use_default_target_path = always_use_default_target_path

    @override
    async def on_authentication_success(
        self,
        request: ServerRequestInterface,
        token: TokenInterface,
    ) -> ResponseInterface:
        """Redirect to the kept page or the default target, dropping the form's last error."""
        del token
        session = parked_session_of(request)
        target = self._default_target_path
        if session is not None:
            _ = await session.remove(SecurityRequestAttributes.AUTHENTICATION_ERROR)
            target = await self._kept_target_of(request, session)
        return self._http_utils.create_redirect_response(request, target)

    async def _kept_target_of(
        self, request: ServerRequestInterface, session: SessionInterface
    ) -> str:
        """Return the kept page of the request's origin, removed as followed, or the default."""
        if self._always_use_default_target_path:
            return self._default_target_path
        kept = await get_target_path(session, self._firewall_name)
        if kept is None:
            return self._default_target_path
        await remove_target_path(session, self._firewall_name)
        return kept if is_same_origin(request, kept) else self._default_target_path
