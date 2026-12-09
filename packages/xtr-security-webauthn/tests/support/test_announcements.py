"""The announcements keep every event of the classes listened for, in order."""

from __future__ import annotations

import pytest

from tests.support.announcements import Announcements


class _First:
    pass


class _Second:
    pass


class _Ignored:
    pass


@pytest.mark.anyio
async def test_it_keeps_the_events_listened_for_in_order() -> None:
    announcements = Announcements(_First, _Second)
    first, second = _First(), _Second()

    _ = await announcements.dispatcher.dispatch(second)
    _ = await announcements.dispatcher.dispatch(_Ignored())
    _ = await announcements.dispatcher.dispatch(first)

    assert announcements.events == [second, first]
    assert announcements.kinds() == [_Second, _First]
