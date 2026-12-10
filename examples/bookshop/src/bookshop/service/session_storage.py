"""The sessions the shop firewall keeps — in this process.

A stateful firewall builds every request's session from the `SessionStorageInterface` the
application registers: the form login's errors travel in one, a successful login rotates it,
and a pending sign-in of the second step waits in it between the two factors. The memory one
keeps them in this process alone — a deployment of several workers gives the storage a shared
backend instead, and keeps it server-side either way: fresh backup codes wait in the session
for the enrolment page to show once, and a cookie-carried session would hand them to the
browser and to whatever logs it.
"""

from __future__ import annotations

from xtr_dependency_injection import as_service
from xtr_http_foundation import MemorySessionStorage, SessionStorageInterface

__all__ = ["session_storage"]


@as_service
def session_storage() -> SessionStorageInterface:
    """Keep the shop firewall's sessions — a pending sign-in among them — in this process."""
    return MemorySessionStorage()
