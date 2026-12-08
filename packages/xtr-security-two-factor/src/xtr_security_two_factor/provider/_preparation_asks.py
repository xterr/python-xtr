"""Asking, on a request, for the provider of a pending sign-in to be prepared.

A moment of the second step asks for a preparation — the code form shown, a
pending sign-in sent to it, a first factor that just succeeded — and the
preparation itself happens once the response is decided, after anything else
the request does to the token. The ask travels on the request's state bag, the
mapping every listener of the request shares: the pending token whose provider
asked for now is to be prepared.
"""

from __future__ import annotations

from collections.abc import MutableMapping
from typing import TYPE_CHECKING, Final, cast

from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
    TwoFactorTokenInterface,
)

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface

__all__ = ["ask_for_preparation", "take_asked_preparation"]

#: The key the ask is kept under on the request's state bag.
_KEY: Final = "_xtr_two_factor_preparation"


def ask_for_preparation(request: ServerRequestInterface, token: TwoFactorTokenInterface) -> None:
    """Ask for the provider ``token`` asks for now to be prepared, once ``request`` is answered.

    A request carrying no state bag — one no firewall ran for — is answered
    by nothing that prepares, so the ask goes nowhere.
    """
    bag = request.get_attribute(SecurityRequestAttributes.STATE_BAG)
    if isinstance(bag, MutableMapping):
        cast("MutableMapping[str, object]", bag)[_KEY] = token


def take_asked_preparation(bag: MutableMapping[str, object]) -> TwoFactorTokenInterface | None:
    """Return the pending token whose provider the request asked to prepare, taking the ask away."""
    asked = bag.pop(_KEY, None)
    return asked if isinstance(asked, TwoFactorTokenInterface) else None
