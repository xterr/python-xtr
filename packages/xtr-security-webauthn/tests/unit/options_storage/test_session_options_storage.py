"""Options a ceremony issued, kept in the request's session until its response comes back."""

from __future__ import annotations

import datetime
import json
from typing import cast

import pytest
from xtr_clock import MockClock
from xtr_http_foundation import MemorySessionStorage, Session

from tests.support.sessions import a_request, in_a_session
from tests.unit.options_storage._items import ISSUED_AT, a_login_item, a_registration_item
from xtr_security_webauthn.exception import InvalidConfigurationError
from xtr_security_webauthn.options_storage._session_items import PENDING_KEY
from xtr_security_webauthn.options_storage.session_options_storage import SessionOptionsStorage

pytestmark = pytest.mark.anyio

_NOW = ISSUED_AT + datetime.timedelta(seconds=10)


def _storage(now: datetime.datetime = _NOW) -> SessionOptionsStorage:
    return SessionOptionsStorage(MockClock(now))


async def test_an_item_stored_is_taken_once() -> None:
    request = in_a_session(Session(MemorySessionStorage()))
    storage = _storage()
    item = a_login_item()
    await storage.store(request, item)

    first = await storage.take(request, item.options.challenge)
    second = await storage.take(request, item.options.challenge)

    assert first == item
    assert second is None


async def test_a_challenge_no_item_carries_takes_nothing_and_leaves_the_others() -> None:
    request = in_a_session(Session(MemorySessionStorage()))
    storage = _storage()
    item = a_login_item()
    await storage.store(request, item)

    assert await storage.take(request, b"\x09" * 32) is None
    assert await storage.take(request, item.options.challenge) == item


async def test_an_item_taken_at_its_end_is_expired_and_gone() -> None:
    request = in_a_session(Session(MemorySessionStorage()))
    item = a_login_item()
    await _storage().store(request, item)

    late = _storage(item.expires_at)

    assert await late.take(request, item.options.challenge) is None
    assert await _storage().take(request, item.options.challenge) is None


async def test_an_item_taken_just_before_its_end_is_handed_over() -> None:
    request = in_a_session(Session(MemorySessionStorage()))
    item = a_login_item()
    await _storage().store(request, item)

    just_before = _storage(item.expires_at - datetime.timedelta(milliseconds=1))

    assert await just_before.take(request, item.options.challenge) == item


async def test_at_most_five_items_wait_the_oldest_dropped_first() -> None:
    request = in_a_session(Session(MemorySessionStorage()))
    storage = _storage()
    items = [a_login_item(bytes([n]) * 32) for n in range(1, 8)]
    for item in items:
        await storage.store(request, item)

    taken = [await storage.take(request, item.options.challenge) for item in items]

    assert taken == [None, None, *items[2:]]


async def test_a_registration_waits_beside_a_sign_in() -> None:
    request = in_a_session(Session(MemorySessionStorage()))
    storage = _storage()
    login, registration = a_login_item(b"\x01" * 32), a_registration_item()
    await storage.store(request, login)
    await storage.store(request, registration)

    taken = await storage.take(request, registration.options.challenge)

    assert taken is not None
    assert taken.options == registration.options
    assert taken.user_entity is not None
    assert await storage.take(request, login.options.challenge) == login


async def test_the_session_keeps_the_items_as_plain_json() -> None:
    sessions = MemorySessionStorage()
    session = Session(sessions)
    await _storage().store(in_a_session(session), a_registration_item())
    await session.save()

    kept = await sessions.read(session.get_id())

    assert kept
    assert json.loads(json.dumps(kept)) == kept


async def test_a_request_in_no_session_cannot_store_options() -> None:
    with pytest.raises(InvalidConfigurationError, match="options_storage"):
        await _storage().store(a_request(), a_login_item())


async def test_a_request_in_no_session_takes_nothing() -> None:
    assert await _storage().take(a_request(), a_login_item().options.challenge) is None


async def test_an_unreadable_document_beside_an_item_is_no_item_and_is_dropped() -> None:
    session = Session(MemorySessionStorage())
    request = in_a_session(session)
    storage = _storage()
    item = a_login_item()
    await storage.store(request, item)
    pending = cast("list[object]", await session.get(PENDING_KEY))
    await session.set(PENDING_KEY, [*pending, {"type": "nonsense"}])

    taken = await storage.take(request, item.options.challenge)

    assert taken == item
    assert await session.get(PENDING_KEY) == []


async def test_a_session_holding_only_unreadable_documents_takes_nothing() -> None:
    session = Session(MemorySessionStorage())
    request = in_a_session(session)
    await session.set(PENDING_KEY, [{"type": "nonsense"}, "not even an object"])

    assert await _storage().take(request, a_login_item().options.challenge) is None
