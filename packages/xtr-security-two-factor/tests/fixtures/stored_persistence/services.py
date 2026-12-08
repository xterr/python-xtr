"""The storage the fixture counts the codes it emails in."""

from __future__ import annotations

from xtr_dependency_injection import as_service
from xtr_rate_limiter import InMemoryStorage, StorageInterface

__all__ = ["fixture_rate_limiter_storage"]


@as_service
def fixture_rate_limiter_storage() -> StorageInterface:
    """The storage the fixture's limits count in, in this process's memory."""
    return InMemoryStorage()
