"""The fixture's storages: the sessions, and the counts of the codes emailed."""

from __future__ import annotations

from xtr_dependency_injection import as_service
from xtr_http_foundation import MemorySessionStorage, SessionStorageInterface
from xtr_rate_limiter import InMemoryStorage, StorageInterface

__all__ = ["rate_limiter_storage", "session_storage"]


@as_service
def session_storage() -> SessionStorageInterface:
    """Keep the sessions — pending options and second steps among them — in this process."""
    return MemorySessionStorage()


@as_service
def rate_limiter_storage() -> StorageInterface:
    """Count the codes emailed to each user in this process."""
    return InMemoryStorage()
