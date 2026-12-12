"""The dispatcher the tests read the second step's announcements off."""

from __future__ import annotations

from dataclasses import dataclass

import pytest
from xtr_event_dispatcher_contracts import Event
from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_http.event import FactorChangedEvent

from tests.support.announcements import Announcements

pytestmark = pytest.mark.anyio


@dataclass(frozen=True)
class _Heard(Event):
    name: str


@dataclass(frozen=True)
class _Ignored(Event):
    name: str


async def test_it_keeps_every_event_of_the_classes_it_listens_for_in_order() -> None:
    announcements = Announcements(_Heard)
    first, second = _Heard("first"), _Heard("second")

    _ = await announcements.dispatcher.dispatch(first)
    _ = await announcements.dispatcher.dispatch(second)

    assert announcements.events == [first, second]


async def test_it_keeps_no_event_of_another_class() -> None:
    announcements = Announcements(_Heard)

    _ = await announcements.dispatcher.dispatch(_Ignored("elsewhere"))

    assert announcements.events == []


async def test_it_names_the_class_of_every_event_in_order() -> None:
    announcements = Announcements(_Heard, _Ignored)

    _ = await announcements.dispatcher.dispatch(_Ignored("one"))
    _ = await announcements.dispatcher.dispatch(_Heard("two"))

    assert announcements.kinds() == [_Ignored, _Heard]


async def test_it_reads_each_change_of_factors_and_only_those() -> None:
    announcements = Announcements(_Heard, FactorChangedEvent)

    _ = await announcements.dispatcher.dispatch(_Heard("aside"))
    _ = await announcements.dispatcher.dispatch(
        FactorChangedEvent(InMemoryUser("ada"), "staff", "email", "removed", "ada@example.com"),
    )

    assert announcements.factor_changes() == [
        ("ada", "staff", "email", "removed", "ada@example.com"),
    ]
