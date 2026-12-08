"""An application holding nothing but the orm bundle, on the database a test points it at.

The stored repositories open units of work of their own through the kernel's
scope factory and reach their sessions through its connection registry; this is
the kernel that hands both out, so each unit is a real one: its session built
as the bundle builds it, closed when the unit ends.
"""

from __future__ import annotations
