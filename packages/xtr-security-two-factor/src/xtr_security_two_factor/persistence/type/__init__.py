"""The column type the mapped tables keep their instants in.

One decorator over the plain type a database already has, settling an instant
in UTC so every backend reads it the same. Referenced by the mapping directly,
so nothing has to register it with a connection, and a generated revision
renders it as itself.
"""

from __future__ import annotations

from .utc_datetime import UtcDateTime

__all__ = ["UtcDateTime"]
