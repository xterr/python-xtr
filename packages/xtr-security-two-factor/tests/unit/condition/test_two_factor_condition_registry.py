"""The conditions every second step must meet, asked in order."""

from __future__ import annotations

from typing import final, override

import pytest
from xtr_event_dispatcher import EventDispatcher

from tests.support.sign_in import a_context
from xtr_security_two_factor.authentication_context_interface import (
    AuthenticationContextInterface,
)
from xtr_security_two_factor.condition.two_factor_condition_interface import (
    TwoFactorConditionInterface,
)
from xtr_security_two_factor.condition.two_factor_condition_registry import (
    TwoFactorConditionRegistry,
)
from xtr_security_two_factor.event.two_factor_authentication_skipped_event import (
    TwoFactorAuthenticationSkippedEvent,
)

pytestmark = pytest.mark.anyio


@final
class _Condition(TwoFactorConditionInterface):
    """Answers what it was told to, and records the contexts it was asked about."""

    def __init__(self, *, answer: bool) -> None:
        self._answer = answer
        self.asked: list[AuthenticationContextInterface] = []

    @override
    async def should_perform_two_factor_authentication(
        self,
        context: AuthenticationContextInterface,
    ) -> bool:
        self.asked.append(context)
        return self._answer


@final
class _Announcements:
    """A dispatcher, and every skipped step announced on it."""

    def __init__(self) -> None:
        self.skipped: list[TwoFactorAuthenticationSkippedEvent] = []
        self.dispatcher = EventDispatcher()
        self.dispatcher.add_listener(TwoFactorAuthenticationSkippedEvent, self._record)

    async def _record(self, event: TwoFactorAuthenticationSkippedEvent) -> None:
        self.skipped.append(event)


@final
class _UnreachableCondition(TwoFactorConditionInterface):
    """A condition whose store cannot be reached: asked, it raises."""

    @override
    async def should_perform_two_factor_authentication(
        self,
        context: AuthenticationContextInterface,
    ) -> bool:
        del context
        raise ConnectionError("The trusted browsers' store is unreachable.")


async def test_a_sign_in_every_condition_allows_goes_through_a_second_step() -> None:
    registry = TwoFactorConditionRegistry(
        [_Condition(answer=True), _Condition(answer=True)],
        _Announcements().dispatcher,
    )

    assert await registry.should_perform_two_factor_authentication(a_context())


async def test_a_sign_in_no_condition_weighs_goes_through_a_second_step() -> None:
    registry = TwoFactorConditionRegistry([], _Announcements().dispatcher)

    assert await registry.should_perform_two_factor_authentication(a_context())


async def test_the_first_condition_saying_no_skips_the_step() -> None:
    registry = TwoFactorConditionRegistry(
        [_Condition(answer=True), _Condition(answer=False)],
        _Announcements().dispatcher,
    )

    assert not await registry.should_perform_two_factor_authentication(a_context())


async def test_the_conditions_after_the_first_no_are_not_asked() -> None:
    after = _Condition(answer=True)
    registry = TwoFactorConditionRegistry(
        [_Condition(answer=False), after],
        _Announcements().dispatcher,
    )

    _ = await registry.should_perform_two_factor_authentication(a_context())

    assert after.asked == []


async def test_every_condition_is_asked_about_the_first_factor() -> None:
    first, second = _Condition(answer=True), _Condition(answer=True)
    context = a_context()

    _ = await TwoFactorConditionRegistry(
        [first, second],
        _Announcements().dispatcher,
    ).should_perform_two_factor_authentication(context)

    assert first.asked == [context]
    assert second.asked == [context]


async def test_a_skipped_step_is_announced_with_the_condition_that_said_no() -> None:
    announcements = _Announcements()
    context = a_context(firewall_name="admin")
    refusing = _Condition(answer=False)
    registry = TwoFactorConditionRegistry(
        [_Condition(answer=True), refusing],
        announcements.dispatcher,
    )

    _ = await registry.should_perform_two_factor_authentication(context)

    assert announcements.skipped == [
        TwoFactorAuthenticationSkippedEvent(
            request=context.get_request(),
            token=context.get_token(),
            firewall_name="admin",
            condition=refusing,
        ),
    ]


async def test_a_step_that_goes_ahead_is_not_announced() -> None:
    announcements = _Announcements()
    registry = TwoFactorConditionRegistry([_Condition(answer=True)], announcements.dispatcher)

    _ = await registry.should_perform_two_factor_authentication(a_context())

    assert announcements.skipped == []


async def test_a_condition_that_cannot_answer_fails_the_sign_in_and_skips_nothing() -> None:
    """An error is no "no": nothing is skipped, nor announced, for want of an answer."""
    announcements = _Announcements()
    registry = TwoFactorConditionRegistry([_UnreachableCondition()], announcements.dispatcher)

    with pytest.raises(ConnectionError, match="unreachable"):
        _ = await registry.should_perform_two_factor_authentication(a_context())

    assert announcements.skipped == []
