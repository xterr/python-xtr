"""The stores the fixture registers: the session always, the counters where asked."""

from __future__ import annotations

from xtr_dependency_injection import as_service, when_not
from xtr_http_foundation import MemorySessionStorage, SessionStorageInterface
from xtr_rate_limiter import InMemoryStorage, StorageInterface

from tests.fixtures.refused_firewalls.config import UNCOUNTED_ENV, UNTHROTTLED_ENV

__all__ = ["fixture_rate_limiter_storage", "fixture_session_storage"]


@as_service
def fixture_session_storage() -> SessionStorageInterface:
    """The fixture's session storage, in this process's memory."""
    return MemorySessionStorage()


@as_service
@when_not(UNCOUNTED_ENV, UNTHROTTLED_ENV)
def fixture_rate_limiter_storage() -> StorageInterface:
    """The storage the fixture's limits count in, in this process's memory."""
    return InMemoryStorage()
