"""What decides whether a first factor's success leads to a second step at all."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )

__all__ = ["TwoFactorConditionInterface"]


@runtime_checkable
class TwoFactorConditionInterface(Protocol):
    """One reason a sign-in may go through without its second step.

    Asked after the first factor, before any provider is asked whether the
    user has a second factor: a condition says no for a reason that has
    nothing to do with what the user enrolled — the kind of first factor, the
    network it came from, a device the user trusted. Asynchronous, so a
    condition may read a store.
    """

    async def should_perform_two_factor_authentication(
        self,
        context: AuthenticationContextInterface,
    ) -> bool:
        """Tell whether the sign-in ``context`` describes should go through a second step."""
        ...
