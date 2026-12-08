"""What builds the context the second step decides on."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_http.authenticator.passport.passport import Passport

    from .authentication_context_interface import AuthenticationContextInterface

__all__ = ["AuthenticationContextFactoryInterface"]


@runtime_checkable
class AuthenticationContextFactoryInterface(Protocol):
    """Builds the context of a first factor, for the second step to decide on.

    The seam an application replaces to hand its conditions and providers a
    context of its own — one carrying a tenant read off the request, say —
    without touching what reads it.
    """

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

        Args:
            request: The request the first factor arrived with.
            token: The token the first factor created.
            passport: The passport the first factor was checked with.
            firewall_name: The firewall the sign-in runs on.
            realm: The realm the firewall keeps its users' second factors
                under.
        """
        ...
