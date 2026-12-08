"""The services the fixture registers: the stores it keeps.

The session storage is the application's to register — the security bundle
never builds one on its behalf — and so is the storage the codes are counted
in. Everything the second step shares is the bundle's.
"""

from __future__ import annotations

from xtr_dependency_injection import as_service
from xtr_http_foundation import MemorySessionStorage, SessionStorageInterface
from xtr_rate_limiter import InMemoryStorage, StorageInterface

__all__ = ["fixture_rate_limiter_storage", "fixture_session_storage"]


@as_service
def fixture_session_storage() -> SessionStorageInterface:
    """The fixture's session storage, in this process's memory."""
    return MemorySessionStorage()


@as_service
def fixture_rate_limiter_storage() -> StorageInterface:
    """The storage the fixture's limits count in, in this process's memory."""
    return InMemoryStorage()
