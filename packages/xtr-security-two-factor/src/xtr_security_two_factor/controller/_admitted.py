"""A request an enrolment action may act on, as the guard admitted it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
    from xtr_http_foundation.session import SessionInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor._two_factor_firewall import TwoFactorFirewall

__all__ = ["Admitted"]


@final
@dataclass(frozen=True, slots=True)
class Admitted:
    """A request an enrolment action may act on, and what it acts for.

    Attributes:
        user: The user signed in.
        token: The finished sign-in.
        firewall: The firewall serving the request, running the step.
        as_json: Whether the answer is JSON rather than a redirect.
        session: The request's session, or ``None`` when it keeps none.
    """

    user: UserInterface
    token: TokenInterface
    firewall: TwoFactorFirewall
    as_json: bool
    session: SessionInterface | None
