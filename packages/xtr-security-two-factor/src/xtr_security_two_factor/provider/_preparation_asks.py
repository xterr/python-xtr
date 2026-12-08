"""Asking, on a request, for the provider of a pending sign-in to be prepared.

A moment of the second step asks for a preparation — the code form shown, a
pending sign-in sent to it, a first factor that just succeeded — and the
preparation itself happens once the response is decided, after anything else
the request does to the token. The ask travels on the request's state bag, the
mapping every listener of the request shares: the pending token whose provider
asked for now is to be prepared, and the realm its firewall keeps the user's
second factors under.
"""

from __future__ import annotations

from collections.abc import MutableMapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, cast, final

from xtr_security_http.security_request_attributes import SecurityRequestAttributes

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface

    from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
        TwoFactorTokenInterface,
    )

__all__ = ["AskedPreparation", "ask_for_preparation", "take_asked_preparation"]

#: The key the ask is kept under on the request's state bag.
_KEY: Final = "_xtr_two_factor_preparation"


@final
@dataclass(frozen=True, slots=True)
class AskedPreparation:
    """What a request asked to prepare: the pending token, and the realm of its firewall."""

    token: TwoFactorTokenInterface
    realm: str


def ask_for_preparation(
    request: ServerRequestInterface,
    token: TwoFactorTokenInterface,
    realm: str = "default",
) -> None:
    """Ask for the provider ``token`` asks for now to be prepared, once ``request`` is answered.

    A request carrying no state bag — one no firewall ran for — is answered
    by nothing that prepares, so the ask goes nowhere.
    """
    bag = request.get_attribute(SecurityRequestAttributes.STATE_BAG)
    if isinstance(bag, MutableMapping):
        cast("MutableMapping[str, object]", bag)[_KEY] = AskedPreparation(token, realm)


def take_asked_preparation(bag: MutableMapping[str, object]) -> AskedPreparation | None:
    """Return what the request asked to prepare, taking the ask away."""
    asked = bag.pop(_KEY, None)
    return asked if isinstance(asked, AskedPreparation) else None
