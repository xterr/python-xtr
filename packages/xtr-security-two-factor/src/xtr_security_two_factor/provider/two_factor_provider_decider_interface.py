"""What picks the provider a pending sign-in asks for first."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
        TwoFactorTokenInterface,
    )
    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )

__all__ = ["TwoFactorProviderDeciderInterface"]


@runtime_checkable
class TwoFactorProviderDeciderInterface(Protocol):
    """Picks the provider a user with several second factors is asked for first.

    A pending sign-in asks for one factor at a time, by default in the order
    the providers were registered. A decider puts another one first when the
    step starts — the one the user chose, the one the device suits.
    Asynchronous, so a decider may read a preference the application keeps
    in a store.
    """

    async def get_preferred_two_factor_provider(
        self,
        active_providers: Sequence[str],
        token: TwoFactorTokenInterface,
        context: AuthenticationContextInterface,
    ) -> str | None:
        """Return the name of the provider to ask for first, or ``None`` to keep the order.

        A name that is not among ``active_providers`` is ignored: a user is
        never asked for a factor they do not have.

        Args:
            active_providers: The providers the user must prove, in
                registration order.
            token: The pending token the step starts with.
            context: The outcome of the first factor.
        """
        ...
