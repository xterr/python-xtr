"""The counts the shop firewall and its second step keep — in this process.

The `StorageInterface` the rate limiter counts in is the application's to register: the shop
firewall's login throttling counts the passwords its form is tried with, the second step's
throttling counts the codes submitted per account, and the passkey sign-in counts each
client's requests for options. The memory one keeps the counts in this process alone — a
deployment of several workers gives the storage a shared backend instead, so the counts span
them.
"""

from __future__ import annotations

from xtr_dependency_injection import as_service
from xtr_rate_limiter import InMemoryStorage, StorageInterface

__all__ = ["rate_limiter_storage"]


@as_service
def rate_limiter_storage() -> StorageInterface:
    """Count the shop's passwords, its codes and its options in this process."""
    return InMemoryStorage()
