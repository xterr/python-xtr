"""The factory of the context the package ships."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from .authentication_context import AuthenticationContext
from .authentication_context_factory_interface import AuthenticationContextFactoryInterface

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_http.authenticator.passport.passport import Passport

    from .authentication_context_interface import AuthenticationContextInterface

__all__ = ["AuthenticationContextFactory"]


@final
class AuthenticationContextFactory(AuthenticationContextFactoryInterface):
    """Builds the :class:`~xtr_security_two_factor.authentication_context.AuthenticationContext`."""

    __slots__ = ()

    @override
    def create(
        self,
        request: ServerRequestInterface,
        token: TokenInterface,
        passport: Passport,
        firewall_name: str,
        *,
        realm: str = "default",
    ) -> AuthenticationContextInterface:
        """Return the context of the first factor that created ``token``.

        Raises:
            InvalidArgumentError: When ``token`` carries no user, or
                ``firewall_name`` or ``realm`` is empty.
        """
        return AuthenticationContext(request, token, passport, firewall_name, realm=realm)
