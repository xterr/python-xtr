"""The pending options a session keeps, read and dropped as the session storage keeps them."""

from __future__ import annotations

import datetime

import pytest
from xtr_clock import MockClock
from xtr_http_foundation import MemorySessionStorage, Session

from tests.support.sessions import in_a_session
from tests.unit.options_storage._items import ISSUED_AT, a_login_item, a_registration_item
from xtr_security_webauthn.options_storage._session_items import PENDING_KEY, drop_pending
from xtr_security_webauthn.options_storage.session_options_storage import SessionOptionsStorage

pytestmark = pytest.mark.anyio

_NOW = ISSUED_AT + datetime.timedelta(seconds=10)


async def _session_holding_both() -> Session:
    session = Session(MemorySessionStorage())
    storage = SessionOptionsStorage(MockClock(_NOW))
    await storage.store(in_a_session(session), a_login_item(b"\x01" * 32))
    await storage.store(in_a_session(session), a_registration_item())
    return session


async def test_dropping_one_ceremony_leaves_the_others_waiting() -> None:
    session = await _session_holding_both()
    storage = SessionOptionsStorage(MockClock(_NOW))

    await drop_pending(session, ceremony="registration")

    request = in_a_session(session)
    assert await storage.take(request, a_registration_item().options.challenge) is None
    assert await storage.take(request, b"\x01" * 32) == a_login_item(b"\x01" * 32)


async def test_dropping_every_ceremony_leaves_nothing_waiting() -> None:
    session = await _session_holding_both()
    storage = SessionOptionsStorage(MockClock(_NOW))

    await drop_pending(session)

    request = in_a_session(session)
    assert await storage.take(request, a_registration_item().options.challenge) is None
    assert await storage.take(request, b"\x01" * 32) is None


async def test_a_session_holding_nothing_is_left_untouched() -> None:
    session = Session(MemorySessionStorage())

    await drop_pending(session, ceremony="registration")
    await drop_pending(session)

    assert not await session.has(PENDING_KEY)
