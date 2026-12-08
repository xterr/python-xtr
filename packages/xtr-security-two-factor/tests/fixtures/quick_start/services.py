"""The quick start's stores: the sessions, and the counts of the codes submitted."""

from __future__ import annotations

from xtr_dependency_injection import as_service
from xtr_http_foundation import MemorySessionStorage, SessionStorageInterface
from xtr_rate_limiter import InMemoryStorage, StorageInterface

__all__ = ["rate_limiter_storage", "session_storage"]


@as_service
def session_storage() -> SessionStorageInterface:
    """Keep the sessions — a pending sign-in among them — in this process."""
    return MemorySessionStorage()


@as_service
def rate_limiter_storage() -> StorageInterface:
    """Count the codes submitted for each account in this process."""
    return InMemoryStorage()
