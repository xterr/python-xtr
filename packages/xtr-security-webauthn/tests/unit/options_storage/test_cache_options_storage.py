"""Options a ceremony issued, kept in a cache pool and claimed under a lock to be taken."""

from __future__ import annotations

import datetime

import pytest
from xtr_cache import ArrayAdapter
from xtr_clock import MockClock
from xtr_lock import InMemoryStore, LockFactory

from tests.support.ceremonies import CHALLENGE
from tests.support.sessions import a_request
from tests.unit.options_storage._items import ISSUED_AT, a_login_item
from xtr_security_webauthn._digest import digest
from xtr_security_webauthn.options_storage.cache_options_storage import CacheOptionsStorage

pytestmark = pytest.mark.anyio

_NOW = ISSUED_AT + datetime.timedelta(seconds=10)


def _pool() -> ArrayAdapter:
    # The pool ends an entry by a clock of its own, which reads the same instant.
    return ArrayAdapter(clock=MockClock(_NOW))


def _storage(
    pool: ArrayAdapter, locks: LockFactory, now: datetime.datetime = _NOW
) -> CacheOptionsStorage:
    return CacheOptionsStorage(pool, locks, clock=MockClock(now))


async def test_an_item_stored_is_taken_once_from_any_request() -> None:
    storage = _storage(_pool(), LockFactory(InMemoryStore()))
    item = a_login_item()
    await storage.store(a_request(), item)

    first = await storage.take(a_request(), item.options.challenge)
    second = await storage.take(a_request(), item.options.challenge)

    assert first == item
    assert second is None


async def test_a_challenge_no_item_carries_takes_nothing() -> None:
    storage = _storage(_pool(), LockFactory(InMemoryStore()))
    await storage.store(a_request(), a_login_item())

    assert await storage.take(a_request(), b"\x09" * 32) is None


async def test_an_item_taken_at_its_end_is_expired_and_gone() -> None:
    pool, locks = _pool(), LockFactory(InMemoryStore())
    item = a_login_item()
    await _storage(pool, locks).store(a_request(), item)

    assert await _storage(pool, locks, item.expires_at).take(a_request(), CHALLENGE) is None
    assert await _storage(pool, locks).take(a_request(), CHALLENGE) is None


async def test_the_cached_entry_ends_with_the_item() -> None:
    pool = _pool()
    item = a_login_item()
    await _storage(pool, LockFactory(InMemoryStore())).store(a_request(), item)

    cached = await pool.get_item(f"webauthn_options.{digest(CHALLENGE)}")

    assert cached.is_hit()
    assert cached.metadata.get("expiry") == item.expires_at.timestamp()


async def test_an_item_claimed_by_another_taker_is_not_handed_over_and_stays() -> None:
    pool, locks = _pool(), LockFactory(InMemoryStore())
    storage = _storage(pool, locks)
    item = a_login_item()
    await storage.store(a_request(), item)
    claim = locks.create_lock(f"webauthn:options:{digest(CHALLENGE)}")
    assert await claim.acquire()

    contended = await storage.take(a_request(), CHALLENGE)
    await claim.release()

    assert contended is None
    assert await storage.take(a_request(), CHALLENGE) == item


async def test_an_unreadable_cached_document_is_ignored() -> None:
    pool, locks = _pool(), LockFactory(InMemoryStore())
    storage = _storage(pool, locks)
    item = a_login_item()
    await storage.store(a_request(), item)
    cached = await pool.get_item(f"webauthn_options.{digest(item.options.challenge)}")
    _ = cached.set({"type": "nonsense"})
    _ = await pool.save(cached)

    assert await storage.take(a_request(), item.options.challenge) is None
