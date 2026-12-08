"""What the second step knows of the first factor it follows."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface
    from xtr_security_http.authenticator.passport.passport import Passport

__all__ = ["AuthenticationContextInterface"]


@runtime_checkable
class AuthenticationContextInterface(Protocol):
    """The outcome of a first factor, as the second step weighs it.

    Built once the first factor created its token, and handed to everything
    deciding whether a second step starts and how: each condition, each
    provider asked whether the user has its factor, the decider choosing the
    provider asked for first. Each reads what it needs from this one object —
    the request, the token, the passport — so a condition an application adds
    needs nothing the step does not already hand it.
    """

    def get_request(self) -> ServerRequestInterface:
        """Return the request the first factor arrived with."""
        ...

    def get_token(self) -> TokenInterface:
        """Return the token the first factor created."""
        ...

    def get_passport(self) -> Passport:
        """Return the passport the first factor was checked with; its badges say how."""
        ...

    def get_user(self) -> UserInterface:
        """Return the user the first factor authenticated."""
        ...

    def get_firewall_name(self) -> str:
        """Return the firewall the sign-in runs on."""
        ...

    def get_realm(self) -> str:
        """Return the realm the firewall keeps its users' second factors under."""
        ...
