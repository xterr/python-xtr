"""Two requests taking one pending item at once, against each storage.

The cache storage claims an item under a lock and deletes it, so of any number
of takers exactly one is handed it. The session storage cannot promise that: a
session is loaded and written whole per request, so two requests of one session
each load the item and each take it. The ceremony stays single use by its
binding instead — an assertion is accepted once by the record's use count and
its last challenge, an attestation once by the unique credential id. The
outcome is asserted as it stands, so a change to it is noticed.
"""

from __future__ import annotations

import asyncio
import datetime

import pytest
from xtr_cache import ArrayAdapter
from xtr_clock import MockClock
from xtr_http_foundation import MemorySessionStorage, Session
from xtr_lock import InMemoryStore, LockFactory

from tests.support.sessions import a_request, in_a_session, reattached
from tests.unit.options_storage._items import ISSUED_AT, a_login_item
from xtr_security_webauthn.options_storage.cache_options_storage import CacheOptionsStorage
from xtr_security_webauthn.options_storage.session_options_storage import SessionOptionsStorage

pytestmark = pytest.mark.anyio

_NOW = ISSUED_AT + datetime.timedelta(seconds=10)

#: How many requests take one item at once.
_TAKERS = 5


async def test_the_cache_storage_hands_one_item_to_exactly_one_of_its_takers() -> None:
    storage = CacheOptionsStorage(
        ArrayAdapter(clock=MockClock(_NOW)), LockFactory(InMemoryStore()), clock=MockClock(_NOW)
    )
    item = a_login_item()
    await storage.store(a_request(), item)

    taken = await asyncio.gather(
        *(storage.take(a_request(), item.options.challenge) for _ in range(_TAKERS))
    )

    assert [outcome for outcome in taken if outcome is not None] == [item]


async def test_two_requests_of_one_session_each_take_the_item_they_both_loaded() -> None:
    sessions = MemorySessionStorage()
    storage = SessionOptionsStorage(MockClock(_NOW))
    issuing = Session(sessions)
    item = a_login_item()
    await storage.store(in_a_session(issuing), item)
    await issuing.save()
    one, other = reattached(sessions, issuing), reattached(sessions, issuing)

    taken = await asyncio.gather(
        storage.take(in_a_session(one), item.options.challenge),
        storage.take(in_a_session(other), item.options.challenge),
    )
    await one.save()
    await other.save()

    assert taken == [item, item]
