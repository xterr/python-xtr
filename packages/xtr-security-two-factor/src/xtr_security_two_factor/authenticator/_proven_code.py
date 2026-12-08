"""What a code proved, kept from the token's creation to the login's success."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
    from xtr_security_core.authentication.token.token_interface import TokenInterface

    from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
        TwoFactorTokenInterface,
    )

__all__ = ["ProvenCode", "complete_current_provider"]


@final
@dataclass(frozen=True, slots=True)
class ProvenCode:
    """What a code proved, kept from the token's creation to the login's success.

    Attributes:
        token: The token the authenticator handed back for it.
        pending: The pending token the code was submitted for.
        in_place_of_the_provider: Whether a code of its own kind — a backup
            code — proved the step, rather than the provider asked for now.
    """

    token: TokenInterface
    pending: TwoFactorTokenInterface
    in_place_of_the_provider: bool


def complete_current_provider(
    pending: TwoFactorTokenInterface,
    *,
    in_place_of_the_provider: bool,
) -> None:
    """Take the provider ``pending`` asks for now off it: a login proved it.

    A code proving the step in place of the provider — a backup code — never
    went through the provider, so whatever the provider sends before its own
    check was never needed: it is counted prepared, then proven.
    """
    provider_name = pending.get_current_two_factor_provider()
    if provider_name is None:
        return
    if in_place_of_the_provider:
        pending.set_two_factor_provider_prepared(provider_name)
    pending.set_two_factor_provider_complete(provider_name)
