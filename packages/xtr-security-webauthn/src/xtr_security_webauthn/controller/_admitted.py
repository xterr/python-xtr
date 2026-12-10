"""A request a passkey route admitted, and what it may act for."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
    from xtr_http_foundation import Session
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_webauthn._webauthn_firewall import WebauthnFirewall

__all__ = ["Admitted"]


@final
@dataclass(frozen=True, slots=True)
class Admitted:
    """The finished, recent sign-in a passkey action acts for, on a firewall running passkeys.

    Attributes:
        user: The signed-in user, as the firewall reloaded them.
        token: The sign-in.
        firewall: The firewall serving the request.
        session: The request's session, when the firewall keeps one.
    """

    user: UserInterface
    token: TokenInterface
    firewall: WebauthnFirewall
    session: Session | None
