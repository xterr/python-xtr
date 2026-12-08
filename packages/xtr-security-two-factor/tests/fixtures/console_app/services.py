"""The storage the codes sent by email are counted in."""

from __future__ import annotations

from xtr_dependency_injection import as_service
from xtr_rate_limiter import InMemoryStorage, StorageInterface

__all__ = ["console_rate_limiter_storage"]


@as_service
def console_rate_limiter_storage() -> StorageInterface:
    """The storage the codes sent are counted in, in this process's memory."""
    return InMemoryStorage()
