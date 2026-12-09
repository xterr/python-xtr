"""The fixture's storage: the sessions, which keep pending options and sign-ins."""

from __future__ import annotations

from xtr_dependency_injection import as_service
from xtr_http_foundation import MemorySessionStorage, SessionStorageInterface

__all__ = ["session_storage"]


@as_service
def session_storage() -> SessionStorageInterface:
    """Keep the sessions — pending options among them — in this process."""
    return MemorySessionStorage()
