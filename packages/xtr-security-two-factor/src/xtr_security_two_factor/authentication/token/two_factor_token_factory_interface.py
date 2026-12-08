"""What creates the pending token a sign-in holds between its two steps."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_core.authentication.token.token_interface import TokenInterface

    from .two_factor_token_interface import TwoFactorTokenInterface

__all__ = ["TwoFactorTokenFactoryInterface"]


@runtime_checkable
class TwoFactorTokenFactoryInterface(Protocol):
    """Creates the pending token that replaces the first factor's, when a second step starts.

    The seam an application replaces to hold a pending token of its own
    making — one carrying more than the step needs — without touching what
    decides that the step starts.
    """

    def create(
        self,
        authenticated_token: TokenInterface,
        firewall_name: str,
        provider_names: Sequence[str],
    ) -> TwoFactorTokenInterface:
        """Return the pending token holding back ``authenticated_token``.

        Args:
            authenticated_token: The token the first factor created.
            firewall_name: The firewall the second step runs on.
            provider_names: The names of the providers the user must prove, in
                the order they are offered.
        """
        ...
