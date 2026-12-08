"""The pending sign-in a firewall's second step let through, parked on the request.

The step that holds a pending sign-in to the paths of its second step runs for
every request the sign-in makes, and parks what it found on the request's state
bag — the mapping every listener of the request and the framework's own request
share: the pending token, and the form it is asked for a code on. What answers
later in the same request reads it back from there rather than from a storage a
singleton cannot hold: the listener turning a denial into the code form, the
page rendering that form.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, final

if TYPE_CHECKING:
    from collections.abc import Mapping, MutableMapping

    from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
        TwoFactorTokenInterface,
    )
    from xtr_security_two_factor.decorator.two_factor_form_context import TwoFactorFormContext

__all__ = ["ParkedSignIn", "park_sign_in", "parked_sign_in"]

#: The key the pending sign-in is parked under on the request's state bag.
_KEY: Final = "_xtr_two_factor_sign_in"


@final
@dataclass(frozen=True, slots=True)
class ParkedSignIn:
    """A pending sign-in a request made, and the form it is asked for a code on.

    Attributes:
        token: The pending token the request carries.
        form: The form the sign-in's code is asked for on, without the error
            the last code failed with: the page rendering it reads that.
    """

    token: TwoFactorTokenInterface
    form: TwoFactorFormContext


def park_sign_in(bag: MutableMapping[str, object], parked: ParkedSignIn) -> None:
    """Park ``parked`` on the request's state bag ``bag``."""
    bag[_KEY] = parked


def parked_sign_in(bag: Mapping[str, object]) -> ParkedSignIn | None:
    """Return the pending sign-in parked on the request's state bag, if one was."""
    parked = bag.get(_KEY)
    return parked if isinstance(parked, ParkedSignIn) else None
