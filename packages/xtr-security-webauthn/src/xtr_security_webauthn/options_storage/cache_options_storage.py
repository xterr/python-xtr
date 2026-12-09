"""Options a ceremony issued, kept in a cache pool and claimed under a lock to be taken."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_clock import SystemClock

from xtr_security_webauthn._digest import digest
from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError
from xtr_security_webauthn.options_storage.options_item import OptionsItem
from xtr_security_webauthn.options_storage.options_storage_interface import (
    OptionsStorageInterface,
)

if TYPE_CHECKING:
    from xtr_cache_contracts import CacheItemPoolInterface
    from xtr_clock import ClockInterface
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_lock import LockFactory

__all__ = ["CacheOptionsStorage"]

_ITEM_KEY: Final = "webauthn_options.{}"
"""The cache key an item waits under, by the digest of its challenge."""

_CLAIM_KEY: Final = "webauthn:options:{}"
"""The lock an item is claimed under while it is taken, by the digest of its challenge."""


@final
class CacheOptionsStorage(OptionsStorageInterface):
    """Keeps the items in a cache pool, each claimed under a lock and deleted to be taken.

    For a stateless firewall, and for several workers that share no session:
    any request holding the challenge can take its item. Taking claims the
    item under an xtr-lock key, reads it and deletes it before letting go of
    the claim, so of any number of requests taking one item at once exactly
    one is handed it — the one storage whose taking is atomic. A request
    finding the item claimed takes nothing, rather than wait for an item that
    will be gone.

    An item is cached under the digest of its challenge, which is the only way
    to reach it: a lookup by digest says nothing, in its timing, about which
    challenges are waiting. The cached entry ends with the item.
    """

    __slots__ = ("_cache_item_pool", "_clock", "_lock_factory", "_lock_ttl")

    def __init__(
        self,
        cache_item_pool: CacheItemPoolInterface,
        lock_factory: LockFactory,
        *,
        lock_ttl: float = 30.0,
        clock: ClockInterface | None = None,
    ) -> None:
        """Keep items in ``cache_item_pool``, claimed through ``lock_factory``.

        Args:
            cache_item_pool: Where the items wait.
            lock_factory: What makes the lock an item is claimed under.
            lock_ttl: How many seconds a claim holds when its taker never lets
                go of it, a worker stopped halfway.
            clock: The reader of the current instant. Defaults to the system
                clock.
        """
        self._cache_item_pool: CacheItemPoolInterface = cache_item_pool
        self._lock_factory: LockFactory = lock_factory
        self._lock_ttl: float = lock_ttl
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    @override
    async def store(self, request: ServerRequestInterface, item: OptionsItem) -> None:
        """Cache ``item`` under the digest of its challenge, ending with it."""
        del request
        cached = await self._cache_item_pool.get_item(
            _ITEM_KEY.format(digest(item.options.challenge))
        )
        _ = cached.set(item.to_json()).expires_at(item.expires_at)
        _ = await self._cache_item_pool.save(cached)

    @override
    async def take(self, request: ServerRequestInterface, challenge: bytes) -> OptionsItem | None:
        """Claim the item of ``challenge``, delete it, and hand it back unless it has ended."""
        del request
        name = digest(challenge)
        key = _ITEM_KEY.format(name)
        claim = self._lock_factory.create_lock(_CLAIM_KEY.format(name), ttl=self._lock_ttl)
        if not await claim.acquire():
            return None
        try:
            cached = await self._cache_item_pool.get_item(key)
            if not cached.is_hit():
                return None
            _ = await self._cache_item_pool.delete_item(key)
        finally:
            await claim.release()
        try:
            item = OptionsItem.from_json(cached.get())
        except InvalidDataError:
            return None
        return None if item.is_expired(self._clock.now()) else item
