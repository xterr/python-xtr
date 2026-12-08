"""The conditions every second step must meet, asked in order."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security_two_factor.event.two_factor_authentication_skipped_event import (
    TwoFactorAuthenticationSkippedEvent,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_event_dispatcher_contracts import EventDispatcherInterface

    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )

    from .two_factor_condition_interface import TwoFactorConditionInterface

__all__ = ["TwoFactorConditionRegistry"]


@final
class TwoFactorConditionRegistry:
    """Asks every condition whether a second step should start, until one says no.

    The first no settles it: the conditions after it are not asked, and one
    of them may be costly — a device the user trusted is read from a store.
    A sign-in that went through without its second step is worth an audit
    line, so the no is announced: a
    :class:`~xtr_security_two_factor.event.two_factor_authentication_skipped_event.TwoFactorAuthenticationSkippedEvent`
    carrying the request, the first factor's token, the firewall and the
    condition that said no.

    A condition that cannot answer raises, and the login fails with it: an
    error is never read as a no, so a step is never skipped — nor announced
    skipped — because a condition could not be weighed.
    """

    __slots__ = ("_conditions", "_event_dispatcher")

    def __init__(
        self,
        conditions: Sequence[TwoFactorConditionInterface],
        event_dispatcher: EventDispatcherInterface,
    ) -> None:
        """Record the conditions, in the order they are asked, and where a skip is announced.

        Args:
            conditions: Every condition a second step must meet, the cheapest
                first.
            event_dispatcher: Where a skipped step is announced.
        """
        self._conditions = tuple(conditions)
        self._event_dispatcher = event_dispatcher

    async def should_perform_two_factor_authentication(
        self,
        context: AuthenticationContextInterface,
    ) -> bool:
        """Tell whether every condition lets the sign-in ``context`` describes go through a step."""
        for condition in self._conditions:
            if not await condition.should_perform_two_factor_authentication(context):
                _ = await self._event_dispatcher.dispatch(
                    TwoFactorAuthenticationSkippedEvent(
                        request=context.get_request(),
                        token=context.get_token(),
                        firewall_name=context.get_firewall_name(),
                        condition=condition,
                    ),
                )
                return False
        return True
