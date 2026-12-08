"""What a token standing for a sign-in halfway through answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

from xtr_security_core.authentication.token.token_interface import TokenInterface

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["TwoFactorTokenInterface"]


@runtime_checkable
class TwoFactorTokenInterface(TokenInterface, Protocol):
    """A sign-in whose first factor is proven and whose second is still pending.

    The token a firewall's storage holds between the two steps. It wraps the
    token the first factor created — the one the sign-in ends with once the
    second step is done — and answers for that token's user and proofs, while
    it grants no role of its own: until the second step is done, nothing the
    user's roles allow may happen.

    It keeps the second step's own state besides: the providers still
    pending, in the order they are offered — the first is the one asked for
    now —, the ones already prepared, and when the step started, which is how
    long a pending sign-in may last is measured from.
    """

    def get_authenticated_token(self) -> TokenInterface:
        """Return the token the first factor created, which the second step completes."""
        ...

    def get_firewall_name(self) -> str:
        """Return the firewall the second step runs on."""
        ...

    def get_two_factor_providers(self) -> Sequence[str]:
        """Return the names of the providers still pending, the current one first."""
        ...

    def prefer_two_factor_provider(self, provider_name: str) -> None:
        """Make ``provider_name`` the current provider, the others keeping their order.

        Raises:
            UnknownTwoFactorProviderError: When ``provider_name`` is not pending.
        """
        ...

    def get_current_two_factor_provider(self) -> str | None:
        """Return the name of the provider asked for now, or ``None`` when none is pending."""
        ...

    def is_two_factor_provider_prepared(self, provider_name: str) -> bool:
        """Tell whether ``provider_name`` was prepared: its code sent, its challenge issued."""
        ...

    def set_two_factor_provider_prepared(self, provider_name: str) -> None:
        """Record that ``provider_name`` was prepared."""
        ...

    def set_two_factor_provider_complete(self, provider_name: str) -> None:
        """Take ``provider_name`` off the pending providers: the user proved it.

        Raises:
            TwoFactorProviderLogicError: When ``provider_name`` was never
                prepared.
            UnknownTwoFactorProviderError: When ``provider_name`` is not pending.
        """
        ...

    def all_two_factor_providers_authenticated(self) -> bool:
        """Tell whether no provider is pending any more: every one offered was proven.

        What a step that asks for every provider the user enrolled waits for;
        a step content with one is done once the first is proven.
        """
        ...

    def get_started_at(self) -> int:
        """Return the Unix timestamp the second step started at."""
        ...
