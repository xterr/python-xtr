"""The factory a pending token is created by, when a second step starts."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_clock import SystemClock

from .two_factor_token import TwoFactorToken
from .two_factor_token_factory_interface import TwoFactorTokenFactoryInterface

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_clock import ClockInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface

    from .two_factor_token_interface import TwoFactorTokenInterface

__all__ = ["TwoFactorTokenFactory"]


@final
class TwoFactorTokenFactory(TwoFactorTokenFactoryInterface):
    """Creates the pending token the package ships, started when it is created.

    Each token is a
    :class:`~xtr_security_two_factor.authentication.token.two_factor_token.TwoFactorToken`.
    The step starts when the token is created: the factory reads its clock
    then, and the token keeps the instant — how long a pending sign-in may
    last is measured from it.
    """

    __slots__ = ("_clock",)

    def __init__(self, clock: ClockInterface | None = None) -> None:
        """Record the clock the second step's start is read from.

        Args:
            clock: The reader of the current instant. Defaults to the system clock.
        """
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    @override
    def create(
        self,
        authenticated_token: TokenInterface,
        firewall_name: str,
        provider_names: Sequence[str],
    ) -> TwoFactorTokenInterface:
        """Return a pending token holding back ``authenticated_token``, started now.

        Raises:
            InvalidArgumentError: When ``authenticated_token`` carries no user,
                ``firewall_name`` is empty, or a provider name is empty or
                given twice.
        """
        return TwoFactorToken(
            authenticated_token,
            firewall_name,
            provider_names,
            int(self._clock.now().timestamp()),
        )
